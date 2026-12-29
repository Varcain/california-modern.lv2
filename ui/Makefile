NAME = california_modern
FILES_DSP = ../vst3/Plugin.cpp
FILES_UI = Editor.cpp
UI_TYPE = cairo
DPF_BUILD_DIR = ../build/objects
DPF_TARGET_DIR = ../build/native
NOOPT = true
include $(DPF_PATH)/Makefile.plugins.mk

# Each format needs its own compilation of the editor for bypass polarity.
BUILD_CXX_FLAGS := $(filter-out -MD -MP -ffast-math,$(BUILD_CXX_FLAGS)) -std=c++17 -O3 -fno-fast-math -ffp-contract=off -I../build -I../vst3 -I$(DPF_PATH)/distrho/src
UI_SOURCES := Editor.cpp $(DPF_PATH)/distrho/DistrhoUIMain.cpp
DSP_SOURCES := ../vst3/Plugin.cpp ../build/vst3-host/DistrhoPluginMain.cpp
COMMON := $(UI_SOURCES) ../build/artwork.inc ../vst3/DistrhoPluginInfo.h $(DGL_LIB) Makefile
LIBS := $(DGL_LIB) $(LINK_FLAGS) $(DGL_LIBS) $(SHARED) -Wl,--no-undefined

../build/native/$(NAME)_ui.so: $(COMMON)
	mkdir -p $(@D)
	$(CXX) $(BUILD_CXX_FLAGS) -DDISTRHO_PLUGIN_TARGET_LV2 $(UI_SOURCES) $(LIBS) $(SYMBOLS_LV2UI) -o $@

../build/$(NAME).vst3/Contents/x86_64-linux/$(NAME).so: $(COMMON) $(DSP_SOURCES) ../build/Amp.hpp
	mkdir -p $(@D)
	$(CXX) $(BUILD_CXX_FLAGS) -DDISTRHO_PLUGIN_TARGET_VST3 $(UI_SOURCES) $(DSP_SOURCES) $(LIBS) $(SYMBOLS_VST3) -o $@
