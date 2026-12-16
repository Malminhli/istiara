// Renders a 2x2 sheet of four hands (grayscale, white background) by SDF raymarching.
// Layout matches the Kindred prompt: LA [0,.06,.47,.40], RA [.53,.06,.47,.40], LB [0,.55,...], RB [.53,.55,...]
// usage: hands W H out.pgm
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct { float x, y, z; } v3;
static inline v3 V(float x, float y, float z) { v3 r = {x, y, z}; return r; }
static inline v3 add(v3 a, v3 b) { return V(a.x + b.x, a.y + b.y, a.z + b.z); }
static inline v3 sub(v3 a, v3 b) { return V(a.x - b.x, a.y - b.y, a.z - b.z); }
static inline v3 mul(v3 a, float s) { return V(a.x * s, a.y * s, a.z * s); }
static inline float dot(v3 a, v3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static inline float len(v3 a) { return sqrtf(dot(a, a)); }
static inline v3 nrm(v3 a) { return mul(a, 1.f / len(a)); }
static inline v3 cross(v3 a, v3 b) { return V(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x); }
// rotate v around unit axis k by angle a (Rodrigues)
static v3 rot(v3 v, v3 k, float a) {
  float c = cosf(a), s = sinf(a);
  return add(add(mul(v, c), mul(cross(k, v), s)), mul(k, dot(k, v) * (1 - c)));
}

#define MAXS 40
typedef struct { v3 a, b; float ra, rb; } seg;
static seg S[MAXS];
static int NS;
static float BLEND = 0.9f;

static void cap(v3 a, v3 b, float ra, float rb) { S[NS].a = a; S[NS].b = b; S[NS].ra = ra; S[NS].rb = rb; NS++; }

static inline float sdcap(v3 p, seg *s) {
  v3 pa = sub(p, s->a), ba = sub(s->b, s->a);
  float h = dot(pa, ba) / dot(ba, ba);
  h = h < 0 ? 0 : (h > 1 ? 1 : h);
  return len(sub(pa, mul(ba, h))) - (s->ra + (s->rb - s->ra) * h);
}
static inline float smin(float a, float b, float k) {
  float h = 0.5f + 0.5f * (b - a) / k;
  h = h < 0 ? 0 : (h > 1 ? 1 : h);
  return b + (a - b) * h - k * h * (1 - h);
}
static float scene(v3 p) {
  float d = 1e9f;
  for (int i = 0; i < NS; i++) d = smin(d, sdcap(p, &S[i]), BLEND);
  return d;
}

// Hand frame: x = along forearm toward fingers, y = back of hand (up), z = thumb side.
typedef struct {
  float curl[5][3];  // per finger (thumb, index, middle, ring, pinky), per joint, radians toward palm
  float spread[5];   // around the palm normal
  float wristBend;   // bend of the whole hand at the wrist (negative = droop toward palm)
  float roll;        // roll of the forearm around its axis (pi = palm up)
  float pitch;       // tilt toward camera so the back of the hand shows
  float yaw;         // small turn
} pose;

static v3 HX, HY, HZ, ORG;  // hand basis in world after transforms
static v3 W2(v3 l) { return add(ORG, add(add(mul(HX, l.x), mul(HY, l.y)), mul(HZ, l.z))); }

static void build(pose P, int mirror) {
  NS = 0;
  // forearm basis
  v3 ax = V(1, 0, 0), ay = V(0, 1, 0), az = V(0, 0, 1);
  // roll around x
  ay = rot(ay, ax, P.roll); az = rot(az, ax, P.roll);
  // pitch: tilt around world x so we see the back of the hand (rotate y toward +z)
  v3 X = V(1, 0, 0);
  ax = rot(ax, X, P.pitch); ay = rot(ay, X, P.pitch); az = rot(az, X, P.pitch);
  v3 Y = V(0, 1, 0);
  ax = rot(ax, Y, P.yaw); ay = rot(ay, Y, P.yaw); az = rot(az, Y, P.yaw);
  // forearm from (-34) to wrist (0)
  HX = ax; HY = ay; HZ = az; ORG = V(0, 0, 0);
  cap(W2(V(-44, 0, 0)), W2(V(-0.6f, 0, 0)), 3.15f, 2.05f);
  // wrist bend: rotate hand basis around its z axis
  v3 hx = rot(ax, az, P.wristBend), hy = rot(ay, az, P.wristBend), hz = az;
  HX = hx; HY = hy; HZ = hz; ORG = W2(V(0, 0, 0));
  ORG = V(0, 0, 0);
  // palm: flattened by using several capsules
  float kz[4] = {2.55f, 0.85f, -0.85f, -2.45f};
  float kx[4] = {8.3f, 8.6f, 8.2f, 7.4f};
  float bz[4] = {1.3f, 0.45f, -0.45f, -1.25f};
  for (int f = 0; f < 4; f++) cap(W2(V(0.8f, 0.1f, bz[f])), W2(V(kx[f] - 0.4f, 0.15f, kz[f])), 1.45f, 1.05f);
  cap(W2(V(1.2f, 0.2f, 1.0f)), W2(V(1.2f, 0.2f, -1.0f)), 1.65f, 1.65f);
  // fingers
  float L[4][3] = {{4.3f, 2.5f, 1.9f}, {4.8f, 2.9f, 2.0f}, {4.4f, 2.7f, 1.9f}, {3.4f, 2.0f, 1.7f}};
  float R[4] = {0.86f, 0.9f, 0.84f, 0.74f};
  for (int f = 0; f < 4; f++) {
    v3 p = V(kx[f], 0.1f, kz[f]);
    v3 d = rot(V(1, 0, 0), V(0, 1, 0), -P.spread[f + 1]);  // spread in palm plane
    v3 bendAxis = nrm(cross(d, V(0, 1, 0)));              // bending moves d toward -y
    for (int j = 0; j < 3; j++) {
      d = rot(d, bendAxis, -P.curl[f + 1][j]);
      v3 q = add(p, mul(d, L[f][j]));
      float r0 = R[f] * (1 - 0.08f * j), r1 = R[f] * (1 - 0.08f * (j + 1)) * (j == 2 ? 0.88f : 1);
      cap(W2(p), W2(q), r0, r1);
      p = q;
    }
  }
  // thumb: from the base of the palm on the z side, toward the index, below the palm
  {
    v3 p = V(1.6f, -0.5f, 1.9f);
    v3 d = nrm(V(0.9f, -0.18f, 0.4f));
    d = rot(d, V(0, 1, 0), -P.spread[0]);
    float Lt[3] = {3.1f, 2.4f, 2.0f};
    float Rt[3] = {1.2f, 0.98f, 0.9f};
    for (int j = 0; j < 3; j++) {
      v3 bendAxis = nrm(cross(d, V(0, 1, 0)));
      d = nrm(rot(d, bendAxis, -P.curl[0][j]));
      v3 q = add(p, mul(d, Lt[j]));
      cap(W2(p), W2(q), Rt[j], j == 2 ? Rt[j] * 0.85f : Rt[j + (j < 2)]);
      p = q;
    }
  }
  if (mirror)
    for (int i = 0; i < NS; i++) { S[i].a.x = -S[i].a.x; S[i].b.x = -S[i].b.x; S[i].a.z = S[i].a.z; S[i].b.z = S[i].b.z; }
}

static v3 normal(v3 p) {
  float e = 0.02f;
  return nrm(V(scene(add(p, V(e, 0, 0))) - scene(sub(p, V(e, 0, 0))), scene(add(p, V(0, e, 0))) - scene(sub(p, V(0, e, 0))),
               scene(add(p, V(0, 0, e))) - scene(sub(p, V(0, 0, e)))));
}

// render into tile of size tw x th, world window [x0,x1] x [y0,y1]
static void render(unsigned char *img, int W, int px, int py, int tw, int th, float x0, float x1, float yc) {
  float sc = (x1 - x0) / tw;
  float y1 = yc + th * sc * 0.5f;
  v3 L1 = nrm(V(-0.35f, 0.8f, 0.5f));
  for (int j = 0; j < th; j++)
    for (int i = 0; i < tw; i++) {
      float acc = 0;
      for (int sy = 0; sy < 2; sy++)
        for (int sx = 0; sx < 2; sx++) {
          float wx = x0 + (i + 0.25f + 0.5f * sx) * sc, wy = y1 - (j + 0.25f + 0.5f * sy) * sc;
          v3 o = V(wx, wy, 30), rd = V(0, 0, -1);
          float t = 0, lum = 1;
          for (int k = 0; k < 96; k++) {
            v3 p = add(o, mul(rd, t));
            float d = scene(p);
            if (d < 0.004f) {
              v3 n = normal(p);
              float dif = fmaxf(dot(n, L1), 0);
              float ao = 0;
              for (int a = 1; a <= 4; a++) { float h = 0.35f * a; ao += (h - scene(add(p, mul(n, h)))) / h; }
              ao = 1 - 0.22f * ao; ao = ao < 0.35f ? 0.35f : ao;
              float fres = powf(1 - fmaxf(n.z, 0), 2.2f);
              // skin as mid grey; light -> light grey (small dots), shadow/rim -> dark (big dots)
              lum = 0.2f + 0.5f * dif * ao + 0.06f * ao - 0.22f * fres;
              lum = lum < 0.12f ? 0.12f : (lum > 0.86f ? 0.86f : lum);
              break;
            }
            t += d * 0.9f;
            if (t > 60) break;
          }
          acc += lum;
        }
      img[(py + j) * W + px + i] = (unsigned char)(acc / 4 * 255);
    }
}

int main(int argc, char **argv) {
  int W = atoi(argv[1]), H = atoi(argv[2]);
  unsigned char *img = malloc(W * H);
  memset(img, 255, W * H);
  int tw = (int)(W * 0.47f), th = (int)(H * 0.40f);
  float D = 3.14159265f / 180;
  // world window: the forearm enters from the tile edge, fingertips near the inner edge
  float x0 = -11.5f, x1 = 17.5f;

  // LA — Adam: palm down, limp, index loosely extended and drooping, others gently curled
  pose la = {{{8 * D, 10 * D, 12 * D}, {6 * D, 14 * D, 10 * D}, {38 * D, 44 * D, 24 * D}, {50 * D, 52 * D, 26 * D}, {60 * D, 56 * D, 30 * D}},
             {-6 * D, 4 * D, 0, -4 * D, -9 * D}, -14 * D, 0.0f, 38 * D, 0};
  build(la, 0);
  render(img, W, 0, (int)(H * 0.06f), tw, th, x0, x1, -1.4f);

  // RA — God: index straight and pointing, others relaxed, drooping
  pose ra = {{{10 * D, 16 * D, 14 * D}, {0, 3 * D, 2 * D}, {28 * D, 40 * D, 26 * D}, {36 * D, 46 * D, 28 * D}, {46 * D, 50 * D, 30 * D}},
             {-4 * D, 2 * D, 0, -5 * D, -10 * D}, -6 * D, 0.0f, 34 * D, 0};
  build(ra, 1);
  render(img, W, W - tw, (int)(H * 0.06f), tw, th, -x1, -x0, -1.2f);

  // LB — open hand, fingers spread, palm down, reaching
  pose lb = {{{4 * D, 4 * D, 6 * D}, {4 * D, 6 * D, 4 * D}, {5 * D, 7 * D, 5 * D}, {6 * D, 8 * D, 5 * D}, {8 * D, 9 * D, 6 * D}},
             {-16 * D, 12 * D, 2 * D, -9 * D, -20 * D}, -4 * D, 0.0f, 66 * D, 0};
  build(lb, 0);
  render(img, W, 0, (int)(H * 0.55f), tw, th, x0, x1, -1.0f);

  // RB — open, palm up, fingers curved: ready to receive
  pose rb = {{{6 * D, 10 * D, 10 * D}, {14 * D, 22 * D, 16 * D}, {18 * D, 26 * D, 18 * D}, {22 * D, 28 * D, 18 * D}, {26 * D, 30 * D, 20 * D}},
             {-10 * D, 8 * D, 1 * D, -6 * D, -13 * D}, 8 * D, 3.14159265f, 34 * D, 0};
  build(rb, 1);
  render(img, W, W - tw, (int)(H * 0.55f), tw, th, -x1, -x0, 0.6f);

  FILE *f = fopen(argv[3], "wb");
  fprintf(f, "P5\n%d %d\n255\n", W, H);
  fwrite(img, 1, W * H, f);
  fclose(f);
  return 0;
}
