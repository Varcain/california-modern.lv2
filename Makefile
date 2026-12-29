.DELETE_ON_ERROR:
.DEFAULT_GOAL := all

FAUST ?= faust
FAUST2LV2 ?= faust2lv2
PYTHON ?= python3
LV2DIR ?= $(HOME)/.lv2
VST3DIR ?= $(HOME)/.vst3
DPF_PATH ?= build/framework
DPF_REV := 4238e1c7f0351bbe488d79f0899c540543ac7583

NAME := california_modern
DSP := faust/$(NAME).dsp
LIBS := $(wildcard faust/*.lib)
FAUST_FLAGS := -double -I faust
LV2 := build/$(NAME).lv2
LV2_FILES := $(addprefix $(LV2)/,$(NAME).so $(NAME)_ui.so $(NAME).ttl manifest.ttl modgui.ttl)
MOD_ART := $(addprefix ui/art/,mod-panel.png mod-power.png dial.png mod-screenshot.png thumbnail.png)
MOD_FILES := $(addprefix $(LV2)/modgui/,icon.html panel.css $(notdir $(MOD_ART)))
VST3 := $(NAME).vst3/Contents/x86_64-linux/$(NAME).so
HOST := build/vst3-host/DistrhoPluginMain.cpp
DPF := $(DPF_PATH)/distrho
PUGL := $(DPF_PATH)/dgl/src/pugl-upstream/include/pugl/pugl.h
NATIVE := build/native/$(NAME)_ui.so
UI_DEPS := ui/Makefile ui/Editor.cpp vst3/DistrhoPluginInfo.h build/artwork.inc $(DPF_PATH)/build/libdgl-cairo.a

.PHONY: all lv2 vst3 fetch-dpf install install-lv2 install-vst3 clean
all: lv2 vst3
lv2: $(LV2_FILES) $(MOD_FILES)
vst3: build/$(VST3)

build:
	mkdir -p $@

# Keep faust2lv2's generated files separate from the finished bundle.
build/dsp/$(NAME).lv2/$(NAME).so: $(DSP) $(LIBS) Makefile
	mkdir -p build/dsp
	cp $< build/dsp/
	$(FAUST2LV2) $(FAUST_FLAGS) build/dsp/$(NAME).dsp

$(LV2_FILES) $(MOD_FILES) &: build/dsp/$(NAME).lv2/$(NAME).so $(NATIVE) $(MOD_ART) $(wildcard modgui/*) ui/manifest.ttl Makefile
	mkdir -p $(LV2)/modgui
	cp $< $(NATIVE) modgui/modgui.ttl $(LV2)/
	cat $(dir $<)manifest.ttl ui/manifest.ttl > $(LV2)/manifest.ttl
	# Keep Output_8 stable for automation and mark Power as the LV2 enable port.
	sed -e 's/"Output_7"/"Output_8"/' -e '/"Power_8"/a\        lv2:portProperty lv2:toggled ; lv2:designation lv2:enabled ;' \
	  $(dir $<)$(NAME).ttl > $(LV2)/$(NAME).ttl
	cp modgui/icon.html modgui/panel.css $(MOD_ART) $(LV2)/modgui/

build/Amp.hpp: $(DSP) $(LIBS) Makefile | build
	$(FAUST) $(FAUST_FLAGS) $< -o $@

fetch-dpf: $(PUGL)
$(DPF)/DistrhoPluginMain.cpp: | build
	git clone --no-checkout https://github.com/DISTRHO/DPF.git "$(DPF_PATH)"
	git -C "$(DPF_PATH)" checkout --detach $(DPF_REV)

$(PUGL): | $(DPF)/DistrhoPluginMain.cpp
	git -C "$(DPF_PATH)" submodule update --init dgl/src/pugl-upstream

$(HOST): $(DPF)/DistrhoPluginMain.cpp vst3/host_compat.py Makefile
	$(PYTHON) vst3/host_compat.py "$(DPF)" $(@D)

build/artwork.inc: ui/art/panel.png ui/art/power.png ui/art/pointer.png | build
	cd ui/art && for file in $(notdir $^); do xxd -i -c 32 $$file || exit 1; done > ../../$@.tmp
	mv $@.tmp $@

$(DPF_PATH)/build/libdgl-cairo.a: $(PUGL)
	$(MAKE) -C ui DPF_PATH="$(abspath $(DPF_PATH))" "$(abspath $@)"

$(NATIVE) build/$(VST3): $(UI_DEPS)
	$(MAKE) -C ui DPF_PATH="$(abspath $(DPF_PATH))" ../$@
build/$(VST3): vst3/Plugin.cpp build/Amp.hpp $(HOST)

install: install-lv2 install-vst3
install-lv2: lv2
	install -d "$(DESTDIR)$(LV2DIR)/$(NAME).lv2/modgui"
	install -m 644 $(LV2_FILES) "$(DESTDIR)$(LV2DIR)/$(NAME).lv2/"
	install -m 644 $(MOD_FILES) "$(DESTDIR)$(LV2DIR)/$(NAME).lv2/modgui/"

install-vst3: vst3
	install -Dm755 build/$(VST3) "$(DESTDIR)$(VST3DIR)/$(VST3)"

clean:
	$(RM) -r $(LV2) build/dsp build/$(NAME).vst3 build/Amp.hpp build/vst3-host build/artwork.inc build/native
