#pragma once

#define DISTRHO_PLUGIN_NAME "California Modern"
#define DISTRHO_PLUGIN_LABEL "california_modern"
#define DISTRHO_PLUGIN_URI "https://faustlv2.bitbucket.io/california_modern"
#define DISTRHO_PLUGIN_UNIQUE_ID CaMd

#define DISTRHO_PLUGIN_BRAND "California"
#define DISTRHO_PLUGIN_BRAND_ID CaFa
#define DISTRHO_PLUGIN_MAKER "California"
#define DISTRHO_PLUGIN_LICENSE "GPL-3.0-only"
#define DISTRHO_PLUGIN_HAS_UI 1
#define DISTRHO_PLUGIN_IS_RT_SAFE 1
#define DISTRHO_UI_URI DISTRHO_PLUGIN_URI "#ui"
#define DISTRHO_UI_USE_CAIRO 1
#define DISTRHO_UI_DEFAULT_WIDTH 1232
#define DISTRHO_UI_DEFAULT_HEIGHT 357
#define DISTRHO_UI_USER_RESIZABLE 1

#ifdef DISTRHO_PLUGIN_TARGET_LV2
// The standalone LV2 editor sees Faust's controls starting at port zero.
// Audio and latency follow them, so DPF has no leading ports to skip.
#define DISTRHO_PLUGIN_NUM_INPUTS 0
#define DISTRHO_PLUGIN_NUM_OUTPUTS 0
#else
// Keep the VST3 controller in the processor so its parameter IDs stay stable.
#define DISTRHO_PLUGIN_WANT_DIRECT_ACCESS 1
#define DISTRHO_PLUGIN_NUM_INPUTS 1
#define DISTRHO_PLUGIN_NUM_OUTPUTS 1
#define DISTRHO_PLUGIN_WANT_LATENCY 1
#endif
#define DISTRHO_PLUGIN_VST3_CATEGORIES "Fx|Distortion|Mono"
