// spring_reverb.h - a tank of four springs, computed together in one SIMD register.
//
// Copyright (c) 2026 Blackchief. All rights reserved.
//
// In a real spring, high notes travel more slowly than low ones, so every echo is smeared into the "boing" chirp.
// Here a long chain of stretched allpass filters does that smearing, inside a feedback loop with a delay (the length
// of the spring) and a lowpass (its dull tone). The four springs have different lengths; two feed each ear.

#ifndef FOOBRAK_SPRING_REVERB_H
#define FOOBRAK_SPRING_REVERB_H

#include "synth_core.h"
#include <vector>

namespace foobrak {

class SpringReverb
{
public:
    void prepare(double sampleRate)
    {
        sr_ = (float)sampleRate;
        stretch_ = clamp((int)std::lround(sr_ / 8800.0f), 2, kMaxStretch);    // the chirp bends up to about 4.4 kHz
        size_ = 1; while (size_ < (int)(0.08f * sr_)) size_ <<= 1;
        line_.assign((size_t)size_, splat(0.0f));
        static const float ms[4] = {41.3f, 53.9f, 45.1f, 58.7f};
        for (int i = 0; i < 4; ++i) length_[i] = (int)(ms[i] * 0.001f * sr_);
        reset();
    }
    void reset()
    {
        for (auto& stage : chain_) for (Vec4& v : stage) v = splat(0.0f);
        for (Vec4& v : line_) v = splat(0.0f);
        damp_ = damp2_ = splat(0.0f); low_[0] = low_[1] = 0.0f; write_ = pos_ = 0; quiet_ = kQuiet; mix_ = 0.0f;
    }
    // spring 0..1: how strongly the echoes chirp.
    void set(float mix, float decaySeconds, float toneHz, float spring, float lowCutHz)
    {
        mixTarget_ = mix;
        coefTarget_ = 0.25f + 0.47f * spring;
        dampCoef_ = 1.0f - std::exp(-kTwoPi * clamp(toneHz, 200.0f, 0.4f * sr_) / sr_);
        lowCoef_ = 1.0f - std::exp(-kTwoPi * lowCutHz / sr_);
        const float inChain = kStages * stretch_ * (1.0f - coefTarget_) / (1.0f + coefTarget_);
        for (int i = 0; i < 4; ++i) feedback_[i] = -std::pow(10.0f, -3.0f * ((float)length_[i] + inChain) / (decaySeconds * sr_));
    }

    // Reads the send signal, adds the reverb to outL / outR.
    void process(const float* inL, const float* inR, float* outL, float* outR, int n)
    {
        if (mixTarget_ <= 0.0f && mix_ < 1.0e-4f) { if (quiet_ < kQuiet) reset(); return; }
        float peak = 0.0f;
        for (int i = 0; i < n; ++i) peak += std::fabs(inL[i]) + std::fabs(inR[i]);
        if (peak > 1.0e-6f) quiet_ = 0;
        else if (quiet_ >= kQuiet) { mix_ = mixTarget_; return; }           // the springs have stopped: cost nothing

        coef_ += 0.05f * (coefTarget_ - coef_);
        const Vec4 a = splat(coef_);
        const float mixStep = (mixTarget_ - mix_) / (float)n;
        float energy = 0.0f;
        for (int i = 0; i < n; ++i)
        {
            low_[0] += lowCoef_ * (inL[i] - low_[0]);
            low_[1] += lowCoef_ * (inR[i] - low_[1]);
            const float l = inL[i] - low_[0], r = inR[i] - low_[1];

            Vec4 back;
            for (int k = 0; k < 4; ++k) back[k] = line_[(size_t)((write_ - length_[k]) & (size_ - 1))][k];
            damp_ += dampCoef_ * (back - damp_);
            damp2_ += dampCoef_ * (damp_ - damp2_);

            // The springs share one frame: each pair passes a little to the other without gaining energy (a rotation).
            const Vec4 swapped = __builtin_shufflevector(damp2_, damp2_, 2, 3, 0, 1);
            const Vec4 turn = {0.28f, 0.28f, -0.28f, -0.28f};
            Vec4 x = Vec4{l, 0.7f * l + 0.3f * r, r, 0.7f * r + 0.3f * l} + (0.96f * damp2_ + turn * swapped) * feedback_;
            for (int s = 0; s < kStages; ++s)
            {
                Vec4& z = chain_[s][pos_];
                const Vec4 y = a * x + z;
                z = x - a * y;
                x = y;
            }
            line_[(size_t)write_] = x;
            write_ = (write_ + 1) & (size_ - 1);
            if (++pos_ >= stretch_) pos_ = 0;

            mix_ += mixStep;
            const float wl = damp2_[0] - damp2_[1], wr = damp2_[2] - damp2_[3];
            energy += std::fabs(wl) + std::fabs(wr);
            outL[i] += mix_ * (wl + 0.25f * wr);
            outR[i] += mix_ * (wr + 0.25f * wl);
        }
        if (energy < 2.0e-5f * (float)n) quiet_ += n; else quiet_ = 0;
        if (quiet_ > kQuiet) quiet_ = kQuiet;
    }

private:
    static constexpr int kStages = 44, kMaxStretch = 24, kQuiet = 16384;
    Vec4  chain_[kStages][kMaxStretch];
    std::vector<Vec4> line_;
    Vec4  damp_, damp2_, feedback_ = {0, 0, 0, 0};
    int   length_[4] = {1, 1, 1, 1}, size_ = 1, write_ = 0, pos_ = 0, stretch_ = 5, quiet_ = kQuiet;
    float sr_ = 44100.0f, low_[2] = {0, 0}, lowCoef_ = 0.01f, dampCoef_ = 0.5f, coef_ = 0.5f, coefTarget_ = 0.5f;
    float mix_ = 0.0f, mixTarget_ = 0.0f;
};

} // namespace foobrak

#endif // FOOBRAK_SPRING_REVERB_H
