// Map the host controls to Faust zones and process one mono block at a time.
#include "DistrhoPlugin.hpp"
#include <faust/dsp/dsp.h>
#include <faust/gui/MapUI.h>
#include <faust/gui/meta.h>
#include "Amp.hpp"

START_NAMESPACE_DISTRHO

static constexpr const char* names[] = {
    "Input", "Gain", "Bass", "Mid", "Treble", "Presence", "Master",
    "Output", "Power"
};

static constexpr unsigned count = sizeof(names) / sizeof(names[0]);
static constexpr unsigned output = count - 2;
static constexpr unsigned bypass = count - 1;

class AmpPlugin final : public Plugin {
    mydsp amp;
    float* controls[count];

public:
    AmpPlugin() : Plugin(count, 0, 0) {
        amp.init(int(getSampleRate()));
        MapUI ui;
        amp.buildUserInterface(&ui);
        for (unsigned i = 0; i < count; ++i)
            controls[i] = ui.getParamZone(names[i]);
        setLatency(36);
    }

    uint32_t getVersion() const override { return d_version(1, 0, 0); }

    void initParameter(uint32_t i, Parameter& p) override {
        if (i == bypass) {
            p.initDesignation(kParameterDesignationBypass);
            return;
        }
        p.name = p.symbol = names[i];
        p.hints = kParameterIsAutomatable;
        p.ranges = ParameterRanges(*controls[i], 0, 1);
        if (i == 0) {
            p.ranges.max = 2;
        } else if (i == output) {
            p.ranges = ParameterRanges(*controls[i], -40, 0);
            p.unit = "dB";
        }
    }

    float getParameterValue(uint32_t i) const override {
        return i == bypass ? 1.f - *controls[i] : *controls[i];
    }
    void setParameterValue(uint32_t i, float v) override {
        *controls[i] = i == bypass ? 1.f - v : v;
    }
    void sampleRateChanged(double rate) override { amp.instanceConstants(int(rate)); }
    void activate() override { amp.instanceClear(); }
    void run(const float** inputs, float** outputs, uint32_t frames) override {
        // Inherit the host floating-point mode as the LV2 compute call does.
        float* input = const_cast<float*>(inputs[0]);
        amp.compute(int(frames), &input, outputs);
    }
};

Plugin* createPlugin() { return new AmpPlugin; }
END_NAMESPACE_DISTRHO
