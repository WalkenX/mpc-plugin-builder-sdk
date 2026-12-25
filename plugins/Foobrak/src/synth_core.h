// synth_core.h - the Foobrak sound engine: four oscillators at a time, and one "slot" (one note of one timbre).
//
// Copyright (c) 2026 Blackchief. All rights reserved.
//
// The four oscillators of a slot are computed together in one SIMD register (NEON on the MPC, SSE on a computer),
// using the GCC / Clang vector extensions. That is what makes 64 oscillators affordable on the MPC.

#ifndef FOOBRAK_SYNTH_CORE_H
#define FOOBRAK_SYNTH_CORE_H

#include <cmath>
#include <cstdint>
#include <cstring>
#include "dsp/math.h"
#include "dsp/adsr.h"
#include "dsp/lfo.h"
#include "dsp/noise.h"

namespace foobrak {

using namespace mpc::dsp;

constexpr int kOscs = 4;             // oscillators per slot
constexpr int kSlots = 16;           // 16 slots x 4 = 64 oscillators at most
constexpr int kTick = 16;            // samples between control updates (pitch, filter, pan, LFOs)

typedef float   Vec4  __attribute__((vector_size(16)));
typedef int32_t Mask4 __attribute__((vector_size(16)));

inline Vec4 splat(float x) { return Vec4{x, x, x, x}; }
inline Vec4 select(Mask4 m, Vec4 a) { return (Vec4)(m & (Mask4)a); }                    // a where m, else 0
inline Vec4 positive(Vec4 a) { return select((Mask4)(a > splat(0.0f)), a); }            // max(a, 0)
inline Vec4 absolute(Vec4 a) { return (Vec4)((Mask4)a & Mask4{0x7fffffff, 0x7fffffff, 0x7fffffff, 0x7fffffff}); }
// {sum of l, sum of r, ...}: adds up the four oscillators, left and right at once.
inline Vec4 sumPairs(Vec4 l, Vec4 r)
{
    const Vec4 s = __builtin_shufflevector(l, r, 0, 4, 1, 5) + __builtin_shufflevector(l, r, 2, 6, 3, 7);
    return s + __builtin_shufflevector(s, s, 2, 3, 0, 1);
}
inline bool anyAbove(Vec4 a, float x) { return a[0] > x || a[1] > x || a[2] > x || a[3] > x; }
inline Vec4 wrap01(Vec4 a) { return a - select((Mask4)(a >= splat(1.0f)), splat(1.0f)); }   // for a in [0, 2)

// 2^x, accurate to a small fraction of a cent. Much cheaper than std::pow.
inline float fastPow2(float x)
{
    x = clamp(x, -60.0f, 60.0f);
    const float fl = std::floor(x), f = x - fl;
    const float m = 1.0f + f * (0.69314718f + f * (0.24022651f + f * (0.05550411f + f * (0.00961813f + f * 0.00133336f))));
    const int32_t bits = ((int32_t)fl + 127) << 23;
    float e; std::memcpy(&e, &bits, 4);
    return m * e;
}

// Settings of one timbre, read from the parameters once per block. Shared by every slot playing that timbre.
struct Timbre
{
    enum FilterType { LP24 = 0, LP12, BP, HP };

    int   wave[kOscs] = {2, 2, 2, 2};       // Sine, Triangle, Saw, Square
    float semis[kOscs] = {0};               // semitones, coarse + fine
    float oscLevel[kOscs] = {0};            // 0..1
    float level = 1.0f, pan = 0.0f, octave = 0.0f, width = 0.0f;
    float detune = 0.0f, drift = 0.0f;      // semitones
    float pulseWidth = 0.5f, noise = 0.0f;
    float cutoffLog2 = 10.0f, reso = 0.0f, drive = 0.0f, envOct = 0.0f, keyTrack = 0.0f, velFilter = 0.0f;
    int   type = LP24;
    float amp[4] = {5, 200, 0.8f, 200}, filt[4] = {5, 200, 0.5f, 200};   // ms, ms, 0..1, ms
    int   lfoShape[2] = {0, 0};
    float lfoRate[2] = {1.0f, 1.0f};
    float lfoPitch = 0.0f, lfoCutoff = 0.0f, lfoPwm = 0.0f, lfoPan = 0.0f;
};

// The modulation matrix: each route adds source x amount to a destination, for one timbre or both.
enum ModSource { kSrcOff = 0, kSrcLfo1, kSrcLfo2, kSrcFilterEnv, kSrcAmpEnv, kSrcVelocity, kSrcWheel, kSrcPressure,
                 kSrcKey, kSrcRandom, kSrcWander, kNumSources };
enum ModDest { kDstPitch = 0, kDstDetune, kDstPulseWidth, kDstNoise, kDstCutoff, kDstReso, kDstDrive, kDstLevel, kDstPan,
               kDstWidth, kDstLfo1Rate, kDstLfo2Rate, kNumDests };
constexpr int kRoutes = 8;
struct ModRoute { int source = kSrcOff, dest = 0, timbres = 3; float amount = 0.0f; };

// Values common to all slots for one stretch of audio.
struct Performance
{
    float bend = 0.0f, wheelVibrato = 0.0f, glideCoef = 1.0f, wheel = 0.0f, pressure = 0.0f;
    ModRoute routes[kRoutes];       // only the first numRoutes are in use
    int numRoutes = 0;
};

// One note of one timbre: 4 oscillators + noise -> drive -> stereo filter -> amp envelope.
class Slot
{
public:
    int      note = -1, timbre = 0;
    bool     held = false, sustained = false, arp = false;     // arp: started by the arpeggiator, not by a key
    uint32_t order = 0;

    void prepare(double sampleRate, uint32_t seed)
    {
        sr_ = (float)sampleRate;
        rng_.reseed(seed * 2654435761u + 1u);
        ampEnv_.setSampleRate(sampleRate);
        filtEnv_.setSampleRate(sampleRate / kTick);
        for (auto& l : lfo_) l.setSampleRate(sampleRate / kTick);
        fadeStep_ = 1.0f / (0.003f * sr_);        // a stolen slot fades out in 3 ms
        kill();
    }

    void kill()
    {
        ampEnv_.reset(); filtEnv_.reset(); clearFilter();
        note = -1; held = sustained = pending_ = false; ctrl_ = 0; fade_ = 1.0f;
    }

    bool active() const { return pending_ || ampEnv_.isActive(); }

    // Start a note. If the slot is still sounding (it was stolen), the old note fades out first, so there is no click.
    void start(int newNote, int newTimbre, float velocity, float velGain, float glideFrom, const Timbre& t)
    {
        note = newNote; timbre = newTimbre; held = true; sustained = false; released_ = false;
        nextVelocity_ = velocity; nextVelGain_ = velGain; nextGlideFrom_ = glideFrom;
        if (ampEnv_.isActive()) { pending_ = true; return; }
        begin(t);
    }
    void release()
    {
        held = sustained = false;
        if (pending_) released_ = true;           // let go before it even started
        else { ampEnv_.noteOff(); filtEnv_.noteOff(); }
    }
    int soundingTimbre() const { return sounding_; }
    void setEnvelopes(const Timbre& t)
    {
        ampEnv_.set(t.amp[0], t.amp[1], t.amp[2], t.amp[3]);
        filtEnv_.set(t.filt[0], t.filt[1], t.filt[2], t.filt[3]);
    }

    // Add n samples to L and R. While a stolen slot fades it still plays its old note with its old timbre.
    void render(float* L, float* R, int n, const Timbre* timbres, const Performance& perf)
    {
        while (n > 0 && active())
        {
            if (ctrl_ == 0)
            {
                if (pending_ && (fade_ <= 0.0f || !ampEnv_.isActive())) begin(timbres[timbre]);
                tick(timbres[sounding_], perf);
                ctrl_ = kTick;
            }
            const int m = n < ctrl_ ? n : ctrl_;
            renderChunk(L, R, m);
            L += m; R += m; n -= m; ctrl_ -= m;
        }
    }

private:
    void clearFilter() { a1_ = a2_ = b1_ = b2_ = splat(0.0f); }

    void begin(const Timbre& t)
    {
        ampEnv_.reset(); filtEnv_.reset();
        clearFilter();
        pending_ = false; fade_ = 1.0f; ctrl_ = 0; sounding_ = timbre; soundingNote_ = note;
        velocity_ = nextVelocity_; velGain_ = nextVelGain_;
        pitch_ = nextGlideFrom_ >= 0.0f ? nextGlideFrom_ : (float)note;
        cutoff_ = t.cutoffLog2;
        snapGains_ = true;
        for (int o = 0; o < kOscs; ++o)
        {
            phase_[o] = rng_.nextFloat();          // free-running oscillators: every note is a little different
            driftNow_[o] = driftTarget_[o] = rng_.nextBipolar();
        }
        random_ = rng_.nextBipolar(); wander_ = wanderTarget_ = rng_.nextBipolar();
        lfoSpeed_[0] = lfoSpeed_[1] = 1.0f;
        lfo_[0].reset(0.0f);
        lfo_[1].reset(rng_.nextFloat());           // LFO 2 starts anywhere, so the notes of a chord move apart
        setEnvelopes(t);
        ampEnv_.noteOn(); filtEnv_.noteOn();
        if (released_) { released_ = false; ampEnv_.noteOff(); filtEnv_.noteOff(); }
    }

    // Everything that does not need to be computed for every sample.
    void tick(const Timbre& t, const Performance& perf)
    {
        for (int i = 0; i < 2; ++i) { lfo_[i].setShape(t.lfoShape[i]); lfo_[i].setFrequency(t.lfoRate[i] * lfoSpeed_[i]); }
        const float l1 = lfo_[0].process(), l2 = lfo_[1].process();
        const float env = filtEnv_.process();

        // Matrix.
        if (--driftCount_ <= 0)
        {
            driftCount_ = (int)(sr_ / kTick * (0.2f + 0.4f * rng_.nextFloat()));
            for (int o = 0; o < kOscs; ++o) driftTarget_[o] = rng_.nextBipolar();
            wanderTarget_ = rng_.nextBipolar();
        }
        wander_ += 0.002f * (wanderTarget_ - wander_);
        float mod[kNumDests] = {0.0f};
        if (perf.numRoutes > 0)
        {
            const float source[kNumSources] = {0.0f, l1, l2, env, ampEnv_.level(), velocity_, perf.wheel, perf.pressure,
                                               (pitch_ - 60.0f) * (1.0f / 36.0f), random_, clamp(1.8f * wander_, -1.0f, 1.0f)};
            for (int i = 0; i < perf.numRoutes; ++i)
                if (perf.routes[i].timbres & (1 << sounding_)) mod[perf.routes[i].dest] += source[perf.routes[i].source] * perf.routes[i].amount;
        }
        lfoSpeed_[0] = mod[kDstLfo1Rate] != 0.0f ? fastPow2(clamp(4.0f * mod[kDstLfo1Rate], -6.0f, 6.0f)) : 1.0f;
        lfoSpeed_[1] = mod[kDstLfo2Rate] != 0.0f ? fastPow2(clamp(4.0f * mod[kDstLfo2Rate], -6.0f, 6.0f)) : 1.0f;

        // Pitch of each oscillator.
        pitch_ += perf.glideCoef * ((float)soundingNote_ - pitch_);
        const float base = pitch_ + perf.bend + 12.0f * t.octave + l1 * (t.lfoPitch + perf.wheelVibrato) - 69.0f
                         + 12.0f * mod[kDstPitch];
        static const float kDetune[kOscs] = {-1.0f, 0.8f, 0.37f, -0.45f};
        static const float kSpread[kOscs] = {-1.0f, 1.0f, -0.4f, 0.4f};
        const float smooth = snapGains_ ? 1.0f : 0.15f;
        snapGains_ = false;
        const float pan = clamp(t.pan + l2 * t.lfoPan + mod[kDstPan], -1.0f, 1.0f);
        const float level = t.level * 0.28f * clamp(1.0f + mod[kDstLevel], 0.0f, 2.0f);
        const float detune = t.detune + 0.5f * mod[kDstDetune], width = clamp(t.width + mod[kDstWidth], 0.0f, 1.0f);
        const float noise = clamp(t.noise + mod[kDstNoise], 0.0f, 1.5f), reso = clamp(t.reso + mod[kDstReso], 0.0f, 1.0f);
        const float drive = clamp(t.drive + mod[kDstDrive], 0.0f, 1.0f);
        for (int o = 0; o < kOscs; ++o)
        {
            driftNow_[o] += 0.003f * (driftTarget_[o] - driftNow_[o]);
            const float p = base + t.semis[o] + kDetune[o] * detune + driftNow_[o] * t.drift;
            const float inc = clamp(440.0f * fastPow2(p * (1.0f / 12.0f)) / sr_, 1.0e-6f, 0.45f);
            inc_[o] = inc; invInc_[o] = 1.0f / inc;

            // Wave choice as a mix of the shapes the inner loop makes, so changing it does not click.
            const int w = t.wave[o];
            const float g = t.oscLevel[o];
            approach(mixSine_, o, w == 0 ? g : 0.0f, smooth);
            approach(mixTri_, o, w == 1 ? g : 0.0f, smooth);
            approach(mixSaw_, o, w == 2 ? g * 0.8f : (w == 3 ? g * 0.7f : 0.0f), smooth);
            approach(mixSq_, o, w == 3 ? g * 0.7f : 0.0f, smooth);

            const float where = clamp(pan + kSpread[o] * width, -1.0f, 1.0f);
            approach(gainL_, o, level * std::sqrt(1.0f - where), smooth);
            approach(gainR_, o, level * std::sqrt(1.0f + where), smooth);
        }
        noiseL_ += smooth * (noise * level * std::sqrt(1.0f - pan) - noiseL_);
        noiseR_ += smooth * (noise * level * std::sqrt(1.0f + pan) - noiseR_);
        pwShift_ = 1.0f - clamp(t.pulseWidth + l2 * t.lfoPwm + 0.45f * mod[kDstPulseWidth], 0.05f, 0.95f);

        // Filter.
        cutoff_ += 0.08f * (t.cutoffLog2 - cutoff_);
        const float oct = cutoff_ + env * t.envOct + l1 * t.lfoCutoff + (pitch_ - 60.0f) * (1.0f / 12.0f) * t.keyTrack
                        + (velocity_ - 1.0f) * t.velFilter + 5.0f * mod[kDstCutoff];
        const float hz = clamp(fastPow2(clamp(oct, 3.0f, 15.0f)), 16.0f, 0.45f * sr_);
        const float g = std::tan(kPi * hz / sr_);
        const bool four = t.type == Timbre::LP24;
        kB_ = four ? 1.3f - 1.2f * reso : 1.8f - 1.7f * reso;
        const float kA = 1.7f;
        gA1_ = 1.0f / (1.0f + g * (g + kA)); gA2_ = g * gA1_; gA3_ = g * gA2_;
        gB1_ = 1.0f / (1.0f + g * (g + kB_)); gB2_ = g * gB1_; gB3_ = g * gB2_;
        type_ = t.type;
        const float d = 1.0f + 5.0f * drive;
        driveIn_ = d; driven_ = drive > 0.001f;
        // Hold the loudness roughly steady as drive and resonance go up.
        out_ = (driven_ ? 1.0f / std::sqrt(d) : 1.0f) * (1.0f - 0.45f * reso);
    }

    static void approach(Vec4& v, int i, float target, float amount) { v[i] += amount * (target - v[i]); }

    // One state variable filter step, left and right together (lanes 0 and 1).
    static inline void svf(Vec4 x, Vec4& s1, Vec4& s2, float c1, float c2, float c3, Vec4& bp, Vec4& lp)
    {
        const Vec4 v3 = x - s2;
        bp = c1 * s1 + c2 * v3;
        lp = s2 + c2 * s1 + c3 * v3;
        s1 = 2.0f * bp - s1;
        s2 = 2.0f * lp - s2;
    }

    // Shapes that no oscillator of this slot uses are left out of the inner loop.
    void renderChunk(float* L, float* R, int n)
    {
        const bool square = anyAbove(mixSq_, 1.0e-5f);
        const bool round = anyAbove(mixSine_, 1.0e-5f) || anyAbove(mixTri_, 1.0e-5f);
        if (square) { if (round) renderLoop<true, true>(L, R, n); else renderLoop<true, false>(L, R, n); }
        else        { if (round) renderLoop<false, true>(L, R, n); else renderLoop<false, false>(L, R, n); }
    }

    template <bool Square, bool Round>
    void renderLoop(float* L, float* R, int n)
    {
        const Vec4 one = splat(1.0f), half = splat(0.5f), pw = splat(pwShift_);
        const Vec4 inc = inc_, inv = invInc_, sawMix = mixSaw_, sqMix = mixSq_, triMix = mixTri_, sineMix = mixSine_;
        const float fadeDelta = pending_ ? -fadeStep_ : 0.0f;
        const Vec4 gainL = gainL_, gainR = gainR_, noise = {noiseL_, noiseR_, 0.0f, 0.0f};
        const bool noisy = noiseL_ + noiseR_ > 1.0e-6f;
        Vec4 t = phase_;
        for (int i = 0; i < n; ++i)
        {
            // Two band-limited saws (PolyBLEP written without branches); their difference is a pulse wave.
            const Vec4 u1 = positive(one - t * inv), v1 = positive(one + (t - one) * inv);
            Vec4 osc = (t + t - one + u1 * u1 - v1 * v1) * sawMix;
            if (Square)
            {
                const Vec4 t2 = wrap01(t + pw);
                const Vec4 u2 = positive(one - t2 * inv), v2 = positive(one + (t2 - one) * inv);
                osc -= (t2 + t2 - one + u2 * u2 - v2 * v2) * sqMix;
            }
            if (Round)
            {
                const Vec4 x = one - (t + t);
                const Vec4 par = 4.0f * x * (one - absolute(x));
                osc += (one - 4.0f * absolute(t - half)) * triMix + (par + 0.225f * (par * absolute(par) - par)) * sineMix;
            }
            t = wrap01(t + inc);

            Vec4 in = sumPairs(osc * gainL, osc * gainR);
            if (noisy) in += rng_.nextBipolar() * noise;

            if (driven_)
                for (int c = 0; c < 2; ++c) in[c] = 0.5f * softClip(in[c] * driveIn_ * 2.0f);

            Vec4 bp, lp, y;
            if (type_ == Timbre::LP24)
            {
                Vec4 first;
                svf(in, a1_, a2_, gA1_, gA2_, gA3_, bp, first);
                svf(first, b1_, b2_, gB1_, gB2_, gB3_, bp, lp);
                y = lp;
            }
            else
            {
                svf(in, b1_, b2_, gB1_, gB2_, gB3_, bp, lp);
                y = type_ == Timbre::LP12 ? lp : (type_ == Timbre::BP ? bp * kB_ : in - bp * kB_ - lp);
            }

            const float amp = ampEnv_.process() * velGain_ * fade_ * out_;
            fade_ += fadeDelta;
            if (fade_ < 0.0f) fade_ = 0.0f;
            L[i] += y[0] * amp;
            R[i] += y[1] * amp;
        }
        phase_ = t;
    }

    // Oscillators (one lane each)
    Vec4 phase_ = {0, 0, 0, 0}, inc_ = {0, 0, 0, 0}, invInc_ = {1, 1, 1, 1};
    Vec4 mixSine_ = {0, 0, 0, 0}, mixTri_ = {0, 0, 0, 0}, mixSaw_ = {0, 0, 0, 0}, mixSq_ = {0, 0, 0, 0};
    Vec4 gainL_ = {0, 0, 0, 0}, gainR_ = {0, 0, 0, 0};
    // Filter states: a = first stage (24 dB only), b = main stage
    Vec4 a1_ = {0, 0, 0, 0}, a2_ = {0, 0, 0, 0}, b1_ = {0, 0, 0, 0}, b2_ = {0, 0, 0, 0};

    float sr_ = 44100.0f, pwShift_ = 0.5f, noiseL_ = 0.0f, noiseR_ = 0.0f;
    float gA1_ = 1, gA2_ = 0, gA3_ = 0, gB1_ = 1, gB2_ = 0, gB3_ = 0, kB_ = 1.0f, driveIn_ = 1.0f, out_ = 1.0f;
    float cutoff_ = 10.0f, pitch_ = 60.0f, velocity_ = 1.0f, velGain_ = 1.0f, fade_ = 1.0f, fadeStep_ = 0.01f;
    float nextVelocity_ = 1.0f, nextVelGain_ = 1.0f, nextGlideFrom_ = -1.0f;
    float driftNow_[kOscs] = {0}, driftTarget_[kOscs] = {0};
    float random_ = 0.0f, wander_ = 0.0f, wanderTarget_ = 0.0f, lfoSpeed_[2] = {1.0f, 1.0f};
    int   driftCount_ = 0, ctrl_ = 0, sounding_ = 0, soundingNote_ = 60, type_ = 0;
    bool  pending_ = false, released_ = false, snapGains_ = true, driven_ = false;
    ADSR  ampEnv_, filtEnv_;
    LFO   lfo_[2];
    Xorshift32 rng_;
};

} // namespace foobrak

#endif // FOOBRAK_SYNTH_CORE_H
