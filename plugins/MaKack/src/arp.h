// arp.h - the MaKack arpeggiator: held notes in, a rhythm pattern of note-ons and note-offs out.
//
// SPDX-License-Identifier: MIT
//
// The step number comes from the song position while the MPC plays, and from a free-running clock when it is stopped.
// The pattern is only looked up when a step is played, so changing it takes effect on the very next step, at the same
// place in the bar, and never cuts a sounding note.

#ifndef MAKACK_ARP_H
#define MAKACK_ARP_H

#include <cmath>
#include <cstdint>
#include "dsp/noise.h"

namespace makack {

struct ArpPattern { const char* name; const char* steps; };

// 16 steps each: x note, X accent, o note an octave up, c the whole chord, - hold the note before, . rest
constexpr int kPatterns = 16, kPatternSteps = 16;
static const ArpPattern kArpPatterns[kPatterns] = {
    {"Droit",    "xxxxxxxxxxxxxxxx"}, {"Croches",  "x.x.x.x.x.x.x.x."}, {"Galop",    "X.xxX.xxX.xxX.xx"}, {"Syncope",  ".xx.xx.x.xx.xx.x"},
    {"Tresillo", "X..x..x.X..x..x."}, {"Clave",    "X..x..X...x.X..."}, {"Lofi",     "X--.x-.x..x-.x.."}, {"Funky",    "X.xx..o.X..x.xo."},
    {"Octaves",  "x.o.x.o.x.o.x.o."}, {"Pointe",   "X--x--x--x--x-x-"}, {"Vagues",   "x---x---x--x--x-"}, {"Goutte",   "x.....o...x....."},
    {"Accords",  "c...c..c..c.c..."}, {"Pompe",    "x.c.x.c.x.c.x.cc"}, {"Cinema",   "X-x-x-X-x-x-X-x-"}, {"Nappe",    "c-------c-------"}};

struct ArpSettings
{
    enum Mode { Up = 0, Down, UpDown, Random, Played };
    bool  on = false, latch = false;
    int   mode = Up, octaves = 1, pattern = 0;
    float stepBeats = 0.25f, gate = 0.6f, swing = 0.0f;
};

class Arp
{
public:
    void reset() { numKeys_ = 0; numPlaying_ = 0; pos_ = 0.0; last_ = -1; counter_ = 0; catchUp_ = false; wasPlaying_ = false; pedal_ = false; }

    // Once per block, before any note.
    template <class Host> void beginBlock(const ArpSettings& s, bool playing, bool ppqValid, double ppq, double bpm, double sr, Host& host)
    {
        const bool latchOff = s_.latch && !s.latch, off = s_.on && !s.on, newGrid = s.stepBeats != s_.stepBeats || s.swing != s_.swing;
        s_ = s;
        beatsPerSample_ = (bpm > 1.0 ? bpm : 120.0) / (60.0 * sr);
        if (off) clear(host);
        if (latchOff && !pedal_) dropReleasedKeys();
        const bool locked = playing && ppqValid;
        const bool jumped = locked && (!wasPlaying_ || std::fabs(ppq - pos_) > 0.02);
        if (locked) pos_ = ppq;
        if (jumped || newGrid) findStep();
        wasPlaying_ = locked;
    }

    void keyDown(int note, float velocity, int timbres)
    {
        if (holding() && numDown() == 0) numKeys_ = 0;       // a new chord replaces the latched one
        for (int i = 0; i < numKeys_; ++i)
            if (keys_[i].note == note) { keys_[i].down = true; keys_[i].velocity = velocity; keys_[i].timbres = timbres; return; }
        if (numKeys_ >= kMaxKeys) return;
        if (numKeys_ == 0)
        {
            counter_ = 0;
            if (!wasPlaying_ && numPlaying_ == 0) { pos_ = 0.0; last_ = -1; }             // stopped: start at once
            else catchUp_ = last_ > -1000000000 && pos_ - time(last_) < 0.4 * s_.stepBeats;   // just missed a step: play it now
        }
        keys_[numKeys_++] = {note, velocity, timbres, true};
    }
    void keyUp(int note)
    {
        for (int i = 0; i < numKeys_; ++i) if (keys_[i].note == note) keys_[i].down = false;
        if (!holding()) dropReleasedKeys();
    }
    void setPedal(bool down) { pedal_ = down; if (!holding()) dropReleasedKeys(); }
    template <class Host> void clear(Host& host)
    {
        for (int i = 0; i < numPlaying_; ++i) host.arpNoteOff(playing_[i].note);
        numPlaying_ = 0; numKeys_ = 0; catchUp_ = false;
    }

    // Play everything due now; returns how many samples (1..n) can be rendered before the next event.
    template <class Host> int run(int n, Host& host)
    {
        for (int i = 0; i < numPlaying_;)
        {
            if (playing_[i].samplesLeft <= 0) { host.arpNoteOff(playing_[i].note); playing_[i] = playing_[--numPlaying_]; }
            else { if (playing_[i].samplesLeft < n) n = playing_[i].samplesLeft; ++i; }
        }
        if (!s_.on) return n;
        if (catchUp_) { catchUp_ = false; n = play(last_, n, host); }
        for (int guard = 0; guard < 8; ++guard)
        {
            const double wait = (time(last_ + 1) - pos_) / beatsPerSample_;
            if (wait >= 0.5) { const double w = std::ceil(wait - 0.5); return w < (double)n ? (int)w : n; }
            n = play(++last_, n, host);
        }
        findStep();
        return n;
    }
    void advance(int n)
    {
        pos_ += n * beatsPerSample_;
        for (int i = 0; i < numPlaying_; ++i) playing_[i].samplesLeft -= n;
    }

private:
    static constexpr int kMaxKeys = 32, kMaxPlaying = 128;
    struct Key { int note; float velocity; int timbres; bool down; };
    struct Sounding { int note; int samplesLeft; };

    bool holding() const { return s_.latch || pedal_; }
    int numDown() const { int n = 0; for (int i = 0; i < numKeys_; ++i) n += keys_[i].down ? 1 : 0; return n; }
    void dropReleasedKeys()
    {
        int k = 0;
        for (int i = 0; i < numKeys_; ++i) if (keys_[i].down) keys_[k++] = keys_[i];     // keeps the played order
        numKeys_ = k;
    }
    // Where step k sits, in quarter notes. Swing delays every second step.
    double time(long long k) const { return ((double)k + ((k & 1) ? 0.5 * s_.swing : 0.0)) * s_.stepBeats; }
    // After a jump: the last step that is already over (a step exactly at the position is still to be played).
    void findStep()
    {
        last_ = (long long)std::floor(pos_ / s_.stepBeats) + 1;
        const double eps = 0.5 * beatsPerSample_;
        while (time(last_) >= pos_ - eps) --last_;
    }

    template <class Host> int play(long long k, int n, Host& host)
    {
        if (numKeys_ == 0) return n;
        const char* steps = kArpPatterns[s_.pattern].steps;
        const int at = (int)(((k % kPatternSteps) + kPatternSteps) % kPatternSteps);
        const char c = steps[at];
        if (c == '.' || c == '-') return n;
        int ties = 0;
        while (ties < kPatternSteps - 1 && steps[(at + 1 + ties) % kPatternSteps] == '-') ++ties;
        const int length = (int)((ties + s_.gate) * s_.stepBeats / beatsPerSample_) + 1;
        const float level = c == 'X' ? 1.15f : 0.85f;

        if (c == 'c')
        {
            for (int i = 0; i < numKeys_; ++i) sound(keys_[i], 0, level, length, host);
        }
        else
        {
            const int total = numKeys_ * s_.octaves;
            int i = counter_ % total;
            if (s_.mode == ArpSettings::Down) i = total - 1 - i;
            else if (s_.mode == ArpSettings::UpDown && total > 1)
            {
                i = counter_ % (2 * total - 2);
                if (i >= total) i = 2 * total - 2 - i;
            }
            else if (s_.mode == ArpSettings::Random) i = (int)(rng_.next() % (uint32_t)total);
            counter_ = (counter_ + 1) & 0xffffff;
            const int rank = i % numKeys_;
            sound(s_.mode == ArpSettings::Played ? keys_[rank] : keyByPitch(rank), i / numKeys_ + (c == 'o' ? 1 : 0), level, length, host);
        }
        return n < length ? n : length;
    }
    const Key& keyByPitch(int rank) const
    {
        for (int i = 0; i < numKeys_; ++i)
        {
            int lower = 0;
            for (int j = 0; j < numKeys_; ++j) lower += keys_[j].note < keys_[i].note ? 1 : 0;
            if (lower == rank) return keys_[i];
        }
        return keys_[0];
    }
    template <class Host> void sound(const Key& key, int octave, float level, int length, Host& host)
    {
        int note = key.note + 12 * octave;
        while (note > 127) note -= 12;
        if (numPlaying_ >= kMaxPlaying) return;
        const float v = key.velocity * level;
        host.arpNoteOn(note, v > 1.0f ? 1.0f : v, key.timbres);
        playing_[numPlaying_++] = {note, length};
    }

    ArpSettings s_;
    Key keys_[kMaxKeys];
    Sounding playing_[kMaxPlaying];
    int numKeys_ = 0, numPlaying_ = 0, counter_ = 0;
    double pos_ = 0.0, beatsPerSample_ = 1.0 / 22050.0;
    long long last_ = -1;
    bool catchUp_ = false, wasPlaying_ = false, pedal_ = false;
    mpc::dsp::Xorshift32 rng_{0xB1ACCu};
};

} // namespace makack

#endif // MAKACK_ARP_H
