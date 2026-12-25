// MaKack - a two-timbre polyphonic synthesizer for the MPC, by Blackchief.
//
// SPDX-License-Identifier: MIT
//
// Inspired by the classic compact virtual analogue synths; an original design that contains no code, samples or
// presets from any of them.
//
// Signal path of one note of one timbre (a "slot", see synth_core.h):
//   4 oscillators (each: wave, semitones, fine, level) + noise, spread over the stereo field
//   -> drive -> filter (LP24 / LP12 / BP / HP) with its own envelope -> amp envelope and velocity
//   LFO 1 moves pitch and cutoff, LFO 2 moves pulse width and pan. Both run separately for every note.
//   Eight matrix routes (source x amount -> destination) add to all of this.
//   All slots are summed + spring reverb (spring_reverb.h) -> master volume -> soft limiter.
// The arpeggiator (arp.h) sits before the slots: keys go in, a pattern of notes comes out.
//
// There are 16 slots, so at most 64 oscillators:
//   T1, T2 or Split: one slot per note, 16 notes.   Layer: two slots per note, 8 notes.
// When all slots are busy, the oldest released note is reused first, then the oldest held one.

#include "mpc_plugin.h"
#include "dsp/math.h"
#include "dsp/midi_cc.h"
#include "dsp/smoother.h"
#include "synth_core.h"
#include "arp.h"
#include "spring_reverb.h"

#include <string>
#include <utility>
#include <vector>

using namespace makack;

namespace {

// The order is permanent once projects exist: add new parameters at the end only.
enum GlobalParam { kVolume = 0, kMode, kSplit, kGlide, kBend, kVelocity, kNumGlobals };

// The same block of parameters exists twice, once per timbre.
enum TimbreParam
{
    pWave1, pSemi1, pFine1, pLevel1, pWave2, pSemi2, pFine2, pLevel2,
    pWave3, pSemi3, pFine3, pLevel3, pWave4, pSemi4, pFine4, pLevel4,
    pLevel, pPan, pOctave, pWidth, pDetune, pPulseWidth, pNoise, pDrift,
    pCutoff, pReso, pType, pDrive, pEnvAmt, pKeyTrack, pVelFilter,
    pFAtk, pFDec, pFSus, pFRel, pAAtk, pADec, pASus, pARel,
    pLfo1Shape, pLfo1Rate, pLfo1Pitch, pLfo1Cutoff, pLfo2Shape, pLfo2Rate, pLfo2Pwm, pLfo2Pan,
    kTimbreSize
};
enum SecondPartParam      // added after the two timbres
{
    kArpOn = kNumGlobals + 2 * kTimbreSize, kArpLatch, kArpMode, kArpTimbre, kArpRate, kArpOctaves, kArpGate, kArpSwing, kArpPattern,
    kMatrix,                                                              // kRoutes x (source, dest, amount, timbre)
    kRevMix = kMatrix + 4 * kRoutes, kRevDecay, kRevTone, kRevSpring, kRevSend1, kRevSend2, kRevLowCut,
    kVoices,                                                              // written by the plugin: slots in use
    kSteps,                                                               // the chosen sequence: 16 x (type, note, octave)
    kSeqLength = kSteps + 3 * kPatternSteps, kSeqReset, kSeqClear,
    kPlayStep,                                                            // written by the plugin: 0 = stopped, 1..16
    kNumParams
};
constexpr int T1 = kNumGlobals, T2 = kNumGlobals + kTimbreSize;   // T1 + pCutoff is timbre 1's cutoff

enum Mode { kModeT1 = 0, kModeT2, kModeLayer, kModeSplit };
enum { Sine = 0, Tri, Saw, Square };

} // namespace

class MaKack : public mpc::Plugin
{
public:
    static mpc::PluginInfo makeInfo()
    {
        mpc::PluginInfo i;
        i.name = "MaKack";
        i.vendor = "Blackchief";
        i.uniqueId = MPC_FOURCC('B', '1', '2', 'W');   // must match "uid" in plugin.json
        i.version = 300;    // 0.3.0
        i.isInstrument = true;
        i.numInputs = 0;
        i.numOutputs = 2;
        return i;
    }

    MaKack() : mpc::Plugin(makeInfo())
    {
        using namespace mpc;
        addParam(floatParam ("volume",   "Volume", -40.0f, 6.0f, -6.0f, "dB", 1));
        addParam(choiceParam("mode",     "Timbres", {"T1", "T2", "Layer", "Split"}, kModeLayer));
        addParam(intParam   ("split",    "Split Point", 24, 96, 60));            // first note of timbre 2
        addParam(floatParam ("glide",    "Glide", 0.0f, 2000.0f, 0.0f, "ms", 0, 0.5f));
        addParam(intParam   ("bend",     "Bend Range", 0, 24, 2, "st"));
        addParam(floatParam ("velocity", "Velocity", 0.0f, 100.0f, 50.0f, "%", 0));  // velocity to loudness
        addTimbreParams("t1_", "T1 ");
        addTimbreParams("t2_", "T2 ");
        addArpParams();
        addMatrixParams();
        addParam(floatParam("rev_mix",    "Reverb Mix", 0.0f, 100.0f, 25.0f, "%", 0));
        addParam(logParam  ("rev_decay",  "Rev Decay", 0.3f, 10.0f, 2.8f, "s", 1));
        addParam(logParam  ("rev_tone",   "Rev Tone", 800.0f, 9000.0f, 4200.0f, "Hz", 0));
        addParam(floatParam("rev_spring", "Spring", 0.0f, 100.0f, 55.0f, "%", 0));       // strength of the "boing"
        addParam(floatParam("rev_send1",  "T1 Send", 0.0f, 100.0f, 100.0f, "%", 0));
        addParam(floatParam("rev_send2",  "T2 Send", 0.0f, 100.0f, 100.0f, "%", 0));
        addParam(logParam  ("rev_lowcut", "Rev Low Cut", 20.0f, 1000.0f, 140.0f, "Hz", 0));
        Param voices = intParam("voices", "Voices", 0, kSlots, 0);
        voices.automatable = false;          // a display, not a control
        addParam(voices);
        addSequenceParams();
        if (numParams() != kNumParams) mpc::log("MaKack: parameter count mismatch (%d vs %d)", numParams(), kNumParams);
        addPrograms();
    }

    bool formatValue(int index, float plain, std::string& out) override
    {
        if (index == kVoices) { out = std::to_string((int)std::lround(plain)) + " / " + std::to_string(kSlots); return true; }
        if (index != kSplit) return false;
        static const char* names[12] = {"C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"};
        const int n = (int)std::lround(plain);
        out = std::string(names[n % 12]) + std::to_string(n / 12 - 2) + " (" + std::to_string(n) + ")";
        return true;
    }

    void prepare(double sampleRate, int /*maxBlockSize*/) override
    {
        for (int i = 0; i < kSlots; ++i) slots_[i].prepare(sampleRate, (uint32_t)i + 1u);
        reverb_.prepare(sampleRate);
        controllers_.prepare(sampleRate, 10.0f);
        volume_.setTime(10.0f, sampleRate);
    }

    void reset() override
    {
        for (Slot& s : slots_) s.kill();
        controllers_.reset();
        volume_.snap(dbToGain(get(kVolume)));
        lastNote_ = -1; pedal_ = false;
        arp_.reset();
        reverb_.reset();
        for (float& v : keyVelocity_) v = 0.0f;
        shown_ = -1;                          // after loading, the bank is right and the 16 steps on screen follow it
    }

    // The 16 sequences are saved with the project: "SEQ1", then per sequence its length and 16 steps, 2 bytes each.
    void saveExtraState(std::vector<uint8_t>& out) override
    {
        for (char c : {'S', 'E', 'Q', '1'}) out.push_back((uint8_t)c);
        auto put = [&out](int v) { out.push_back((uint8_t)(v & 255)); out.push_back((uint8_t)(v >> 8)); };
        for (int q = 0; q < kPatterns; ++q)
        {
            put(bank_.length(q));
            for (int i = 0; i < kPatternSteps; ++i) put(bank_.step(q, i).pack());
        }
    }
    void loadExtraState(const uint8_t* data, size_t size) override
    {
        if (size < 4 + (size_t)kPatterns * (kPatternSteps + 1) * 2 || std::memcmp(data, "SEQ1", 4) != 0) return;
        data += 4;
        auto take = [&data]() { const int v = data[0] | (data[1] << 8); data += 2; return v; };
        for (int q = 0; q < kPatterns; ++q)
        {
            bank_.setLength(q, take());
            for (int i = 0; i < kPatternSteps; ++i) bank_.setStep(q, i, Step::unpack((uint16_t)take()));
        }
    }

    void process(mpc::ProcessContext& ctx) override
    {
        readParameters(ctx.sampleRate);
        followSequence(ctx.numFrames, ctx.sampleRate);
        updateArp(ctx);

        // Split the block at each MIDI event, so notes start on the right sample.
        int pos = 0;
        for (int e = 0; e < ctx.numMidiEvents; ++e)
        {
            const mpc::MidiEvent& ev = ctx.midi[e];
            if (ev.sampleOffset > pos) { render(ctx, pos, ev.sampleOffset); pos = ev.sampleOffset; }
            handleMidi(ev);
        }
        render(ctx, pos, ctx.numFrames);

        for (int i = 0; i < ctx.numFrames; ++i)
        {
            const float g = volume_.process();
            ctx.outputs[0][i] = limit(ctx.outputs[0][i] * g);
            ctx.outputs[1][i] = limit(ctx.outputs[1][i] * g);
        }
        showVoices(ctx.numFrames, ctx.sampleRate);
        showStep();
        tellHost();
    }

private:
    // ----- parameters -------------------------------------------------------
    void addTimbreParams(const std::string& id, const std::string& name)
    {
        using namespace mpc;
        auto add = [&](Param p) { p.id = id + p.id; p.name = name + p.name; addParam(p); };
        for (int o = 1; o <= kOscs; ++o)
        {
            const std::string n = std::to_string(o);
            add(choiceParam(("wave" + n).c_str(),  ("Wave " + n).c_str(), {"Sine", "Tri", "Saw", "Square"}, Saw));
            add(intParam   (("semi" + n).c_str(),  ("Semi " + n).c_str(), -24, 24, o == 4 ? -12 : 0, "st"));
            add(floatParam (("fine" + n).c_str(),  ("Fine " + n).c_str(), -50.0f, 50.0f, 0.0f, "ct", 1));
            add(floatParam (("level" + n).c_str(), ("Level " + n).c_str(), 0.0f, 100.0f, 70.0f, "%", 0));
        }
        add(floatParam ("level",   "Level", 0.0f, 100.0f, 80.0f, "%", 0));
        add(floatParam ("pan",     "Pan", -100.0f, 100.0f, 0.0f, "", 0));
        add(intParam   ("octave",  "Octave", -2, 2, 0));
        add(floatParam ("width",   "Width", 0.0f, 100.0f, 70.0f, "%", 0));          // stereo spread of the 4 oscillators
        add(floatParam ("detune",  "Detune", 0.0f, 50.0f, 9.0f, "ct", 1, 0.6f));    // spreads the 4 oscillators in pitch
        add(floatParam ("pw",      "Pulse W", 5.0f, 95.0f, 50.0f, "%", 0));         // for the Square wave
        add(floatParam ("noise",   "Noise", 0.0f, 100.0f, 0.0f, "%", 0, 0.6f));
        add(floatParam ("drift",   "Drift", 0.0f, 100.0f, 25.0f, "%", 0));          // slow random pitch movement
        add(logParam   ("cutoff",  "Cutoff", 20.0f, 18000.0f, 1200.0f, "Hz", 0));
        add(floatParam ("reso",    "Reso", 0.0f, 100.0f, 15.0f, "%", 0));
        add(choiceParam("ftype",   "Filter", {"LP24", "LP12", "BP", "HP"}, 0));
        add(floatParam ("drive",   "Drive", 0.0f, 100.0f, 0.0f, "%", 0));
        add(floatParam ("envamt",  "Env Amt", -100.0f, 100.0f, 25.0f, "%", 0));
        add(floatParam ("keytrk",  "Key Track", 0.0f, 100.0f, 40.0f, "%", 0));
        add(floatParam ("velfilt", "Vel>Cutoff", 0.0f, 100.0f, 20.0f, "%", 0));
        add(logParam   ("fatk",    "Flt Attack", 1.0f, 10000.0f, 900.0f, "ms", 0));
        add(logParam   ("fdec",    "Flt Decay", 1.0f, 10000.0f, 2500.0f, "ms", 0));
        add(floatParam ("fsus",    "Flt Sustain", 0.0f, 100.0f, 50.0f, "%", 0));
        add(logParam   ("frel",    "Flt Release", 1.0f, 10000.0f, 1500.0f, "ms", 0));
        add(logParam   ("aatk",    "Attack", 1.0f, 10000.0f, 350.0f, "ms", 0));
        add(logParam   ("adec",    "Decay", 1.0f, 10000.0f, 1500.0f, "ms", 0));
        add(floatParam ("asus",    "Sustain", 0.0f, 100.0f, 85.0f, "%", 0));
        add(logParam   ("arel",    "Release", 1.0f, 10000.0f, 1400.0f, "ms", 0));
        add(choiceParam("lfo1sh",  "LFO1 Shape", LFO::shapeNames(), 0));
        add(logParam   ("lfo1rt",  "LFO1 Rate", 0.02f, 30.0f, 4.5f, "Hz", 2));
        add(floatParam ("lfo1pit", "LFO1>Pitch", 0.0f, 12.0f, 0.0f, "st", 2, 0.4f));
        add(floatParam ("lfo1cut", "LFO1>Cutoff", -100.0f, 100.0f, 0.0f, "%", 0));
        add(choiceParam("lfo2sh",  "LFO2 Shape", LFO::shapeNames(), 1));
        add(logParam   ("lfo2rt",  "LFO2 Rate", 0.02f, 30.0f, 0.3f, "Hz", 2));
        add(floatParam ("lfo2pwm", "LFO2>PulseW", 0.0f, 100.0f, 0.0f, "%", 0));
        add(floatParam ("lfo2pan", "LFO2>Pan", 0.0f, 100.0f, 0.0f, "%", 0));
    }

    void addArpParams()
    {
        using namespace mpc;
        std::vector<std::string> patterns;
        for (const ArpPattern& p : kArpPatterns) patterns.push_back(p.name);
        addParam(boolParam  ("arp_on",      "Arp", false));
        addParam(boolParam  ("arp_latch",   "Latch", false));                     // keeps playing after the keys are let go
        addParam(choiceParam("arp_mode",    "Arp Mode", {"Up", "Down", "Up/Down", "Random", "Played"}, 0));
        addParam(choiceParam("arp_timbre",  "Arp Timbre", {"T1", "T2", "Both"}, 2));
        addParam(choiceParam("arp_rate",    "Arp Rate", {"1/4", "1/4T", "1/8", "1/8T", "1/16", "1/16T", "1/32"}, 4));   // one step
        addParam(intParam   ("arp_oct",     "Arp Octaves", 1, 4, 1));
        addParam(floatParam ("arp_gate",    "Arp Gate", 5.0f, 100.0f, 60.0f, "%", 0));
        addParam(floatParam ("arp_swing",   "Arp Swing", 0.0f, 100.0f, 0.0f, "%", 0));
        addParam(choiceParam("arp_pattern", "Arp Pattern", patterns, 0));
    }

    // The 16 steps on screen are parameters, so they can be touched, turned and automated. They are a view of the chosen
    // sequence in bank_; followSequence() keeps the two the same.
    void addSequenceParams()
    {
        using namespace mpc;
        for (int i = 1; i <= kPatternSteps; ++i)
        {
            const std::string id = "st" + std::to_string(i) + "_", name = "Step " + std::to_string(i) + " ";
            addParam(choiceParam((id + "type").c_str(), (name + "Type").c_str(), {"Rest", "Note", "Accent", "Chord", "Hold"},      // == Step::Type
                     Step::Note));
            addParam(choiceParam((id + "note").c_str(), (name + "Note").c_str(), {"Auto", "1", "2", "3", "4", "5", "6"}, 0));
            addParam(choiceParam((id + "oct").c_str(),  (name + "Oct").c_str(),  {"-1", "0", "+1", "+2"}, 1));
        }
        addParam(intParam ("seq_len",   "Seq Length", 1, kPatternSteps, kPatternSteps));
        addParam(boolParam("seq_reset", "Seq Reset", false));     // back to the factory pattern; springs back to Off
        addParam(boolParam("seq_clear", "Seq Clear", false));     // all steps to Rest; springs back to Off
        Param play = intParam("seq_play", "Playing Step", 0, kPatternSteps, 0);
        play.automatable = false;            // a display, not a control
        addParam(play);
    }

    void addMatrixParams()
    {
        using namespace mpc;
        for (int i = 1; i <= kRoutes; ++i)
        {
            const std::string id = "mx" + std::to_string(i) + "_", name = "M" + std::to_string(i) + " ";
            addParam(choiceParam((id + "src").c_str(), (name + "Source").c_str(),      // == ModSource
                     {"Off", "LFO 1", "LFO 2", "Filt Env", "Amp Env", "Velocity", "Mod Wheel", "Pressure", "Key", "Random", "Wander"}, 0));
            addParam(choiceParam((id + "dst").c_str(), (name + "Dest").c_str(),        // == ModDest
                     {"Pitch", "Detune", "Pulse W", "Noise", "Cutoff", "Reso", "Drive", "Level", "Pan", "Width", "LFO1 Rate", "LFO2 Rate"}, kDstCutoff));
            addParam(floatParam((id + "amt").c_str(), (name + "Amount").c_str(), -100.0f, 100.0f, 0.0f, "%", 0));
            addParam(choiceParam((id + "tmb").c_str(), (name + "Timbre").c_str(), {"T1", "T2", "Both"}, 2));
        }
    }

    // A program is the default sound plus the listed changes (plain values).
    void program(const char* name, const std::vector<std::pair<int, float>>& changes)
    {
        std::vector<float> v;
        for (int i = 0; i < kSteps; ++i) v.push_back(param(i).def);        // programs leave the 16 sequences alone
        for (const auto& c : changes) v[(size_t)c.first] = c.second;
        if (firstProgram_.empty()) firstProgram_ = v;
        addProgram(name, v);
    }

    void addPrograms()
    {
        program("Brume", {      // the default: a wide, slow analogue pad, with a soft square an octave up
            {T2 + pWave1, Square}, {T2 + pWave2, Square}, {T2 + pWave3, Tri}, {T2 + pWave4, Sine},
            {T2 + pSemi1, 12}, {T2 + pSemi2, 12}, {T2 + pSemi4, 0}, {T2 + pLevel, 55}, {T2 + pCutoff, 900},
            {T2 + pAAtk, 1200}, {T2 + pARel, 2200}, {T2 + pLfo2Pwm, 45}, {T2 + pLfo2Pan, 30},
            {kMatrix + 0, kSrcWander}, {kMatrix + 1, kDstCutoff}, {kMatrix + 2, 14}, {kMatrix + 3, 2},
            {kMatrix + 4, kSrcWheel}, {kMatrix + 5, kDstCutoff}, {kMatrix + 6, 50}, {kMatrix + 7, 2}});
        program("Cinema Strings", {
            {kMode, kModeT1}, {T1 + pSemi3, 12}, {T1 + pLevel3, 45}, {T1 + pDetune, 14}, {T1 + pWidth, 90},
            {T1 + pCutoff, 2200}, {T1 + pReso, 5}, {T1 + pEnvAmt, 12}, {T1 + pAAtk, 600}, {T1 + pARel, 1100},
            {T1 + pLfo1Pitch, 0.06f}, {T1 + pLfo1Rate, 5.2f}, {T1 + pDrift, 45}, {T1 + pLevel, 90}, {kRevMix, 32}, {kRevDecay, 3.5f},
            {kMatrix + 0, kSrcPressure}, {kMatrix + 1, kDstCutoff}, {kMatrix + 2, 35}, {kMatrix + 3, 2}});
        program("Lofi Keys", {
            {kMode, kModeT1}, {T1 + pWave1, Tri}, {T1 + pWave2, Sine}, {T1 + pWave3, Sine}, {T1 + pWave4, Tri},
            {T1 + pSemi2, 12}, {T1 + pLevel2, 30}, {T1 + pSemi4, 0}, {T1 + pDetune, 6}, {T1 + pDrift, 100},
            {T1 + pWidth, 40}, {T1 + pNoise, 5}, {T1 + pCutoff, 850}, {T1 + pEnvAmt, 25}, {T1 + pFAtk, 1}, {T1 + pFDec, 500},
            {T1 + pFSus, 10}, {T1 + pAAtk, 3}, {T1 + pADec, 1800}, {T1 + pASus, 25}, {T1 + pARel, 350},
            {T1 + pDrive, 25}, {T1 + pLfo1Rate, 0.7f}, {T1 + pLfo1Pitch, 0.12f}, {T1 + pLevel, 100}});
        program("Orgue Lointain", {
            {T1 + pWave1, Sine}, {T1 + pWave2, Sine}, {T1 + pWave3, Sine}, {T1 + pWave4, Tri}, {T1 + pSemi2, 12},
            {T1 + pSemi3, 19}, {T1 + pLevel3, 35}, {T1 + pDetune, 4}, {T1 + pCutoff, 3000}, {T1 + pEnvAmt, 0},
            {T1 + pAAtk, 150}, {T1 + pASus, 100}, {T1 + pLfo2Pan, 40},
            {T2 + pDetune, 18}, {T2 + pCutoff, 500}, {T2 + pReso, 35}, {T2 + pEnvAmt, 30}, {T2 + pFAtk, 3500},
            {T2 + pAAtk, 2500}, {T2 + pARel, 3500}, {T2 + pLevel, 55}});
        program("Basse et Nappe", {    // bass below middle C, pad above
            {kMode, kModeSplit}, {T1 + pWave1, Saw}, {T1 + pWave2, Square}, {T1 + pWave3, Sine}, {T1 + pSemi3, -12},
            {T1 + pWave4, Sine}, {T1 + pSemi4, -12}, {T1 + pWidth, 10}, {T1 + pDetune, 5}, {T1 + pCutoff, 350},
            {T1 + pReso, 30}, {T1 + pEnvAmt, 40}, {T1 + pDrive, 30}, {T1 + pFAtk, 1}, {T1 + pFDec, 350}, {T1 + pFSus, 15},
            {T1 + pAAtk, 2}, {T1 + pADec, 600}, {T1 + pASus, 70}, {T1 + pARel, 150}, {T1 + pLevel, 85},
            {T2 + pCutoff, 1600}, {T2 + pDetune, 13}, {T2 + pLfo2Pan, 25}});
        program("Vent du Large", {     // breathy, slow band-pass wash
            {T1 + pType, Timbre::BP}, {T1 + pCutoff, 700}, {T1 + pReso, 45}, {T1 + pNoise, 40}, {T1 + pEnvAmt, 35},
            {T1 + pFAtk, 4000}, {T1 + pAAtk, 1800}, {T1 + pARel, 3500}, {T1 + pLfo1Shape, 1}, {T1 + pLfo1Rate, 0.13f},
            {T1 + pLfo1Cutoff, 30}, {T1 + pDetune, 16}, {T1 + pLevel, 100},
            {T2 + pWave1, Tri}, {T2 + pWave2, Tri}, {T2 + pWave3, Sine}, {T2 + pWave4, Sine}, {T2 + pCutoff, 1500},
            {T2 + pAAtk, 900}, {T2 + pARel, 3000}, {T2 + pLfo2Pan, 60}, {T2 + pLevel, 70},
            {kRevMix, 45}, {kRevDecay, 6}, {kMatrix + 0, kSrcWander}, {kMatrix + 1, kDstPan}, {kMatrix + 2, 60}, {kMatrix + 3, 0},
            {kMatrix + 4, kSrcWander}, {kMatrix + 5, kDstNoise}, {kMatrix + 6, 25}, {kMatrix + 7, 0}});
        program("Funk du Fou", {       // hold a chord: plucky arpeggio, funky pattern
            {kVolume, 0}, {kMode, kModeT1}, {kArpOn, 1}, {kArpPattern, 7}, {kArpOctaves, 2}, {kArpGate, 45}, {kArpSwing, 18},
            {T1 + pWave2, Square}, {T1 + pWave3, Square}, {T1 + pDetune, 7}, {T1 + pCutoff, 420}, {T1 + pReso, 55}, {T1 + pEnvAmt, 50},
            {T1 + pFAtk, 1}, {T1 + pFDec, 260}, {T1 + pFSus, 5}, {T1 + pFRel, 200}, {T1 + pAAtk, 2}, {T1 + pADec, 500},
            {T1 + pASus, 40}, {T1 + pARel, 180}, {T1 + pDrive, 35}, {T1 + pLevel, 100}, {kRevMix, 18}, {kRevSpring, 80},
            {kMatrix + 0, kSrcRandom}, {kMatrix + 1, kDstCutoff}, {kMatrix + 2, 18}, {kMatrix + 3, 0}});
        program("Pluie Lofi", {        // timbre 1 drips, timbre 2 holds the chord underneath
            {kVolume, -2}, {kArpOn, 1}, {kArpTimbre, 0}, {kArpPattern, 6}, {kArpMode, ArpSettings::UpDown}, {kArpOctaves, 2}, {kArpGate, 70}, {kArpSwing, 30},
            {T1 + pWave1, Tri}, {T1 + pWave2, Sine}, {T1 + pWave3, Sine}, {T1 + pWave4, Tri}, {T1 + pSemi2, 12}, {T1 + pSemi4, 0},
            {T1 + pLevel2, 35}, {T1 + pDrift, 100}, {T1 + pCutoff, 1500}, {T1 + pFAtk, 1}, {T1 + pFDec, 400}, {T1 + pFSus, 10},
            {T1 + pAAtk, 2}, {T1 + pADec, 700}, {T1 + pASus, 15}, {T1 + pARel, 500}, {T1 + pNoise, 6}, {T1 + pDrive, 20}, {T1 + pLevel, 100},
            {T2 + pCutoff, 600}, {T2 + pAAtk, 900}, {T2 + pARel, 1800}, {T2 + pLevel, 60}, {kRevMix, 35}, {kRevTone, 2800},
            {kMatrix + 0, kSrcRandom}, {kMatrix + 1, kDstPan}, {kMatrix + 2, 70}, {kMatrix + 3, 0}});

        // Start from the first program, so a fresh instance sounds like the name it shows.
        for (int i = 0; i < kSteps; ++i) set(i, firstProgram_[(size_t)i]);
    }

    void readParameters(double sampleRate)
    {
        volume_.setTarget(dbToGain(get(kVolume)));
        mode_ = getInt(kMode);
        split_ = getInt(kSplit);
        velocitySens_ = get(kVelocity) * 0.01f;
        glideMs_ = get(kGlide);
        perf_.glideCoef = glideMs_ < 1.0f ? 1.0f : 1.0f - std::exp(-(float)kTick / (glideMs_ * 0.00025f * (float)sampleRate));
        bendRange_ = get(kBend);

        perf_.numRoutes = 0;
        for (int i = 0; i < kRoutes; ++i)
        {
            const int b = kMatrix + 4 * i;
            const float amount = get(b + 2) * 0.01f;
            if (getInt(b) == kSrcOff || amount == 0.0f) continue;
            ModRoute& route = perf_.routes[perf_.numRoutes++];
            route.source = getInt(b); route.dest = getInt(b + 1); route.timbres = getInt(b + 3) + 1;
            route.amount = amount * std::fabs(amount);        // fine control around zero
        }

        reverb_.set(sq(get(kRevMix) * 0.01f) * 1.6f, get(kRevDecay), get(kRevTone), get(kRevSpring) * 0.01f, get(kRevLowCut));
        send_[0] = get(kRevSend1) * 0.01f; send_[1] = get(kRevSend2) * 0.01f;

        for (int k = 0; k < 2; ++k)
        {
            const int b = k == 0 ? T1 : T2;
            Timbre& t = timbres_[k];
            for (int o = 0; o < kOscs; ++o)
            {
                t.wave[o] = getInt(b + pWave1 + 4 * o);
                t.semis[o] = get(b + pSemi1 + 4 * o) + get(b + pFine1 + 4 * o) * 0.01f;
                t.oscLevel[o] = sq(get(b + pLevel1 + 4 * o) * 0.01f);
            }
            t.level = sq(get(b + pLevel) * 0.01f);
            t.pan = get(b + pPan) * 0.01f;
            t.octave = get(b + pOctave);
            t.width = get(b + pWidth) * 0.01f;
            t.detune = get(b + pDetune) * 0.01f;
            t.drift = get(b + pDrift) * 0.01f * 0.12f;            // up to +-12 cents
            t.pulseWidth = get(b + pPulseWidth) * 0.01f;
            t.noise = sq(get(b + pNoise) * 0.01f) * 1.5f;
            t.cutoffLog2 = std::log2(get(b + pCutoff));
            t.reso = get(b + pReso) * 0.01f;
            t.type = getInt(b + pType);
            t.drive = get(b + pDrive) * 0.01f;
            t.envOct = get(b + pEnvAmt) * 0.01f * 7.0f;
            t.keyTrack = get(b + pKeyTrack) * 0.01f;
            t.velFilter = get(b + pVelFilter) * 0.01f * 4.0f;
            t.lfoShape[0] = getInt(b + pLfo1Shape); t.lfoShape[1] = getInt(b + pLfo2Shape);
            t.lfoRate[0] = get(b + pLfo1Rate);      t.lfoRate[1] = get(b + pLfo2Rate);
            t.lfoPitch = get(b + pLfo1Pitch);
            t.lfoCutoff = get(b + pLfo1Cutoff) * 0.01f * 4.0f;
            t.lfoPwm = get(b + pLfo2Pwm) * 0.01f * 0.45f;
            t.lfoPan = get(b + pLfo2Pan) * 0.01f;

            // Envelope coefficients cost an exp() each: recompute them only when a time or level moved.
            const float env[8] = {get(b + pAAtk), get(b + pADec), get(b + pASus) * 0.01f, get(b + pARel),
                                  get(b + pFAtk), get(b + pFDec), get(b + pFSus) * 0.01f, get(b + pFRel)};
            bool changed = false;
            for (int i = 0; i < 8; ++i)
            {
                float& v = i < 4 ? t.amp[i] : t.filt[i - 4];
                if (v != env[i]) { v = env[i]; changed = true; }
            }
            if (changed)
                for (Slot& s : slots_) if (s.active() && s.soundingTimbre() == k) s.setEnvelopes(t);
        }
    }

    // ----- notes ------------------------------------------------------------
    // Which timbres a key plays (bit 0: timbre 1, bit 1: timbre 2).
    int timbresOf(int n) const
    {
        if (mode_ == kModeLayer) return 3;
        if (mode_ == kModeSplit) return n < split_ ? 1 : 2;
        return mode_ == kModeT1 ? 1 : 2;
    }

    void handleMidi(const mpc::MidiEvent& ev)
    {
        if (ev.isNoteOn())
        {
            const int n = ev.note() & 127;
            const float vel = (float)ev.velocity() / 127.0f;
            keyVelocity_[n] = vel;
            const int timbres = timbresOf(n);
            startNotes(n, timbres & ~arpTimbres_, vel, false);
            if (timbres & arpTimbres_) arp_.keyDown(n, vel, timbres);
        }
        else if (ev.isNoteOff())
        {
            const int n = ev.note() & 127;
            keyVelocity_[n] = 0.0f;
            arp_.keyUp(n);
            releaseNotes(n, false);
        }
        else if (ev.isAllNotesOff())
        {
            for (float& v : keyVelocity_) v = 0.0f;
            arp_.clear(*this);
            for (Slot& s : slots_) if (s.active() && (s.held || s.sustained)) s.release();
        }
        else
        {
            controllers_.handle(ev);     // pitch bend, mod wheel, pressure, sustain pedal
            const bool down = controllers_.sustain();
            if (pedal_ && !down)
                for (Slot& s : slots_) if (s.active() && s.sustained) s.release();
            if (pedal_ != down) arp_.setPedal(down);
            pedal_ = down;
        }
    }

    // One key can have started two slots (Layer): release the oldest held one of each timbre.
    void releaseNotes(int n, bool arp)
    {
        for (int k = 0; k < 2; ++k)
        {
            Slot* oldest = nullptr;
            for (Slot& s : slots_)
                if (s.active() && s.held && s.arp == arp && s.note == n && s.timbre == k && (!oldest || s.order < oldest->order)) oldest = &s;
            if (!oldest) continue;
            if (pedal_ && !arp) { oldest->held = false; oldest->sustained = true; }
            else oldest->release();
        }
    }

    void startNotes(int n, int timbres, float velocity, bool arp)
    {
        if (timbres == 0) return;
        for (int k = 0; k < 2; ++k) if (timbres & (1 << k)) startNote(n, k, velocity, arp);
        lastNote_ = n;
    }

    void startNote(int n, int timbre, float velocity, bool arp)
    {
        Slot* free = nullptr; Slot* released = nullptr; Slot* held = nullptr;
        for (Slot& s : slots_)
        {
            if (!s.active()) { free = &s; break; }
            Slot*& oldest = (s.held || s.sustained) ? held : released;
            if (!oldest || s.order < oldest->order) oldest = &s;
        }
        Slot& s = free ? *free : (released ? *released : *held);
        s.order = ++counter_;
        s.arp = arp;
        const float from = glideMs_ >= 1.0f && lastNote_ >= 0 ? (float)lastNote_ : -1.0f;
        s.start(n, timbre, velocity, lerp(1.0f, velocity, velocitySens_), from, timbres_[timbre]);
    }

    // ----- sequences --------------------------------------------------------
    // Choosing a sequence brings its steps to the screen; touching a step changes the chosen sequence.
    void followSequence(int numFrames, double sampleRate)
    {
        const int seq = getInt(kArpPattern);
        if (seq != wanted_) { wanted_ = seq; settle_ = 0; }
        if (getBool(kSeqReset)) { bank_.restore(seq); shown_ = -1; settle_ = 1 << 30; write(kSeqReset, 0.0f); }
        if (getBool(kSeqClear)) { bank_.clear(seq); shown_ = -1; settle_ = 1 << 30; write(kSeqClear, 0.0f); }

        if (shown_ == seq)
        {
            for (int i = 0; i < kPatternSteps; ++i) bank_.setStep(seq, i, screenStep(i));
            bank_.setLength(seq, getInt(kSeqLength));
            return;
        }
        // Wait a moment first: while a project loads, parameters arrive one by one, and the bank last.
        if (settle_ < (int)(0.02 * sampleRate)) { settle_ += numFrames; return; }
        for (int i = 0; i < kPatternSteps; ++i)
        {
            const Step s = bank_.step(seq, i);
            write(kSteps + 3 * i, (float)s.type);
            write(kSteps + 3 * i + 1, (float)s.note);
            write(kSteps + 3 * i + 2, (float)(s.octave - Step::kMinOctave));
        }
        write(kSeqLength, (float)bank_.length(seq));
        shown_ = seq;
    }
    Step screenStep(int i) const
    {
        Step s;
        s.type = getInt(kSteps + 3 * i); s.note = getInt(kSteps + 3 * i + 1); s.octave = getInt(kSteps + 3 * i + 2) + Step::kMinOctave;
        return s;
    }
    void showStep()
    {
        const int now = arp_.currentStep() + 1;
        if (now != getInt(kPlayStep)) write(kPlayStep, (float)now);
    }

    // Set one of our own parameters and remember to tell the MPC, a few per block.
    void write(int index, float plain)
    {
        if (get(index) == plain) return;
        set(index, plain);
        changed_[index] = true;
    }
    void tellHost()
    {
        int budget = 8;
        for (int i = kSteps; i < kNumParams && budget > 0; ++i)
            if (changed_[i]) { changed_[i] = false; notifyHostParameterChanged(i); --budget; }
    }

    // ----- arpeggiator ------------------------------------------------------
    void updateArp(const mpc::ProcessContext& ctx)
    {
        static const float beats[7] = {1.0f, 2.0f / 3.0f, 0.5f, 1.0f / 3.0f, 0.25f, 1.0f / 6.0f, 0.125f};
        ArpSettings a;
        a.on = getBool(kArpOn); a.latch = getBool(kArpLatch);
        a.mode = getInt(kArpMode); a.octaves = getInt(kArpOctaves); a.pattern = getInt(kArpPattern);
        a.stepBeats = beats[getInt(kArpRate)];
        a.gate = get(kArpGate) * 0.01f; a.swing = get(kArpSwing) * 0.01f;
        const mpc::Transport& t = ctx.transport;
        arp_.beginBlock(a, t.playing, t.ppqValid, t.ppqPos, t.tempoValid ? t.bpm : 120.0, ctx.sampleRate, *this);

        // Switched on, off or to another timbre while keys are down: hand the held keys over.
        const int timbres = a.on ? getInt(kArpTimbre) + 1 : 0;
        if (timbres == arpTimbres_) return;
        const int toArp = timbres & ~arpTimbres_, toKeys = arpTimbres_ & ~timbres;
        arpTimbres_ = timbres;
        for (Slot& s : slots_)
            if (s.active() && (s.held || s.sustained) && (s.arp ? toKeys : toArp) & (1 << s.timbre)) s.release();
        for (int n = 0; n < 128; ++n)
        {
            if (keyVelocity_[n] <= 0.0f) continue;
            if (timbresOf(n) & toArp) arp_.keyDown(n, keyVelocity_[n], timbresOf(n));
            startNotes(n, timbresOf(n) & toKeys, keyVelocity_[n], false);
        }
    }

public:     // called by Arp
    void arpNoteOn(int n, float velocity, int timbres) { startNotes(n, timbres & arpTimbres_, velocity, true); }
    void arpNoteOff(int n) { releaseNotes(n, true); }

private:
    // ----- audio ------------------------------------------------------------
    void render(mpc::ProcessContext& ctx, int from, int to)
    {
        while (from < to)
        {
            const int n = arp_.run((to - from) < kChunk ? (to - from) : kChunk, *this);
            for (int i = 0; i < n; ++i) controllers_.tick();
            perf_.bend = controllers_.pitchBend() * bendRange_;
            perf_.wheel = controllers_.modWheel();
            perf_.pressure = controllers_.aftertouch();
            perf_.wheelVibrato = perf_.wheel * 0.6f;       // mod wheel: up to 0.6 semitone of LFO 1

            // Each timbre is mixed on its own bus, so it can have its own reverb send.
            float bus[2][2][kChunk], send[2][kChunk];
            for (auto& timbre : bus) for (auto& side : timbre) for (int i = 0; i < n; ++i) side[i] = 0.0f;
            for (Slot& s : slots_)
                if (s.active()) { auto& b = bus[s.soundingTimbre()]; s.render(b[0], b[1], n, timbres_, perf_); }
            for (int side = 0; side < 2; ++side)
                for (int i = 0; i < n; ++i)
                {
                    ctx.outputs[side][from + i] = bus[0][side][i] + bus[1][side][i];
                    send[side][i] = bus[0][side][i] * send_[0] + bus[1][side][i] * send_[1];
                }
            reverb_.process(send[0], send[1], ctx.outputs[0] + from, ctx.outputs[1] + from, n);
            arp_.advance(n);
            from += n;
        }
    }

    // The voice counter on the MAIN page: a parameter the plugin writes itself, at most 15 times a second.
    void showVoices(int numFrames, double sampleRate)
    {
        sinceShown_ += numFrames;
        if (sinceShown_ < (int)(sampleRate / 15.0)) return;
        sinceShown_ = 0;
        int n = 0;
        for (const Slot& s : slots_) n += s.active() ? 1 : 0;
        if (n == getInt(kVoices)) return;
        set(kVoices, (float)n);
        notifyHostParameterChanged(kVoices);
    }

    // Transparent up to -3 dB, then bends smoothly so that big chords never go over full scale.
    static float limit(float x)
    {
        const float a = std::fabs(x);
        if (a <= 0.7f) return x;
        const float y = 0.7f + 0.3f * fastTanh((a - 0.7f) * (1.0f / 0.3f));
        return x < 0.0f ? -y : y;
    }

    std::vector<float> firstProgram_;     // constructor only
    Slot   slots_[kSlots];
    Timbre timbres_[2];
    Performance perf_;
    MidiControllers controllers_;
    Smoother volume_;
    SequenceBank bank_;
    Arp      arp_{bank_};
    int      shown_ = -1, wanted_ = -1, settle_ = 0;      // the sequence on screen, the one asked for, samples since
    bool     changed_[kNumParams] = {false};
    SpringReverb reverb_;
    static constexpr int kChunk = 64;
    float    keyVelocity_[128] = {0.0f};      // keys physically down (0 = up)
    float    send_[2] = {1.0f, 1.0f};
    int      arpTimbres_ = 0, sinceShown_ = 0;
    int      mode_ = kModeLayer, split_ = 60, lastNote_ = -1;
    float    velocitySens_ = 0.5f, glideMs_ = 0.0f, bendRange_ = 2.0f;
    bool     pedal_ = false;
    uint32_t counter_ = 0;
};

MPC_PLUGIN_ENTRY(MaKack)
