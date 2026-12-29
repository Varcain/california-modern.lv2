declare name "California Modern";
declare description "California Modern with a diode-rectified power supply.";
declare license "GPL-3.0-only";

import("stdfaust.lib");
tr = library("triode.lib");
up = library("oversample.lib");
mv = library("master.lib");

// Input is an immediate linear trim. Smooth the pots and output level.
input = hslider("[0]Input",2,0,2,.001);
gain = hslider("[1]Gain",.770,0,1,.001) : si.smoo;
bass = hslider("[2]Bass",.752,0,1,.001) : si.smoo;
mid = hslider("[3]Mid",.298,0,1,.001) : si.smoo;
treble = hslider("[4]Treble",.769,0,1,.001) : si.smoo;
presence = hslider("[5]Presence",1,0,1,.01) : si.smoo;
target = hslider("[6]Master",mv.noon,0,1,.01) : mv.drive;
master = target : si.smoo;
output = hslider("[7]Output [lv2:scalePoint -40dB -40 -20dB -20 -12dB -12 0dB 0]",-12,-40,0,.1)
       : ba.db2linear : si.smoo;

// V1a drives the gain divider. Limit pick noise before the V2a grid.
v1 = library("v1a.lib");
front = v1.stage(gain) : fi.lowpass(2,1800) : fi.highpass(1,5) :
        fi.highshelf(1,-5,2000) : *(ba.db2linear(8.1));

// Bound the grid voltages inside the oversampled coupling networks.
// The cold stage drives V3a through a 15 nF capacitor.
v2 = library("v2a.lib");
v3 = library("v3a.lib");
lead = v2.feed : fi.lowshelf(1,.75,100) : *(ba.db2linear(2)) :
       v3.pair : /(140) : up.twice(tr.bounded(1/1.15)) :
       fi.lowpass(1,min(10500,.42*ma.SR)) : mem : /(.8) : *(ba.db2linear(-2.85));

// Solve the cathode follower, tone stack, Master and long-tailed pair
// input together. Presence loads the stack with the feedback loop open.
v5 = library("v5grid.lib");
tone = v5.tone(96,treble,mid,bass,presence,master);

// At low Master, attenuate the phase inverter input. The makeup gain
// sets how hard the transformer output drives the final soft clipper.
room = 1-master;
pad = 10*room;
trim = .75*room;
makeup = pad*(1-.4*master);
load = library("reflected.lib");
power = fi.lowshelf(1,7.25,160) : *(ba.db2linear(2)) :
        *(ba.db2linear(-pad)) : *(5.7) :
        load.regulated;

// Shape the loaded speaker voltage. Above noon, Bass also lifts low E.
contour = fi.lowpass(2,min(11500,.42*ma.SR)) :
          fi.highshelf(3,8.5,min(6850,.42*ma.SR)) :
          fi.peak_eq(2,5500,3200) : fi.peak_eq(2.65,1420,960) :
          fi.peak_eq(1.65,650,925) : fi.peak_eq(1.8,3050,2450) :
          fi.highshelf(1,7.1,2250) : *(ba.db2linear(-3.25));
depth(x) = x + max(0,2*bass-1)*(wet-x)
with { wet = x : fi.peak_eq(3.2,80,30) : *(ba.db2linear(-.4)); };
secondary = contour : depth : *(ba.db2linear(makeup-trim)) : *(.5) :
            ma.tanh : *(ba.db2linear(-.75)) : *(ba.db2linear(trim));

// Five halfband filter pairs and one alignment delay contribute 36 frames.
frames = 5*up.frames+1;
latency = frames :
    hbargraph("[9]Latency[lv2:reportsLatency][lv2:hidden][lv2:integer]",0,128);

// Match level after all nonlinear stages, leaving the dry path untouched.
amp = *(input) : front : lead : tone : power : secondary : *(output) :
      *(mv.compensation(target));

// Keep both paths running. Match the amp delay on the dry path and
// crossfade for 5 ms on changes. Start in the host's requested state.
enabled = nentry("[8]Power [lv2:integer]",1,0,1,1);

// Count in frames to reach both endpoints without accumulating roundoff.
fadeFrames = .005*ma.SR;
dryFrames = ((enabled < .5)*fadeFrames) : ba.ramp(ba.if(1 : mem,1,1/fadeFrames));
dryMix = dryFrames/fadeFrames;
blend(wet,dry) = ba.if(dryFrames == 0,wet,ba.if(dryFrames == fadeFrames,dry,
    wet*(1-dryMix)+dry*dryMix));
process = _ <: amp,@(frames) : blend : attach(_,latency);
