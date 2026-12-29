#include "DistrhoUI.hpp"
#include <algorithm>
#include <cmath>
#include <cstdio>

START_NAMESPACE_DISTRHO
namespace {
#include "artwork.inc"

struct Range {
    float min, max, initial;
    float span() const { return max - min; }
};
constexpr unsigned power = 8;
constexpr Range range[] = {
    {0,2,2}, {0,1,.770f}, {0,1,.752f}, {0,1,.298f},
    {0,1,.769f}, {0,1,1}, {0,1,.5f}, {-40,0,-12}, {0,1,1}
};

// The LV2 enabled port and the VST3 bypass flag have opposite polarities.
float convertPower([[maybe_unused]] unsigned i, float v) {
#ifdef DISTRHO_PLUGIN_TARGET_VST3
    if (i == power)
        return 1.f - v;
#endif
    return v;
}

double center(int i) { return 341 + 176*i; }

void paint(cairo_t* cr, CairoImage& image, double x, double y, double w, double h,
           int frame = 0, int frames = 1) {
    cairo_save(cr);
    cairo_translate(cr,x,y);
    cairo_rectangle(cr,0,0,w,h);
    cairo_clip(cr);
    cairo_scale(cr,w*frames/image.getWidth(),h/image.getHeight());
    cairo_set_source_surface(cr,image.getSurface(),-frame*double(image.getWidth())/frames,0);
    cairo_pattern_set_filter(cairo_get_source(cr),CAIRO_FILTER_GOOD);
    cairo_paint(cr);
    cairo_restore(cr);
}

class Editor final : public UI {
    CairoImage plate, marker, lever;
    float values[std::size(range)]{};
    int drag = -1;
    double lastY = 0;

    // Cairo and X11 both use the actual host surface, including fractional scaling.
    double scale() const {
        return std::min(getWidth()/1760.,getHeight()/510.);
    }

    static int hit(double x, double y) {
        if (x >= 90 && x <= 230 && y >= 297 && y <= 417)
            return power;
        if (y >= 290 && y <= 426)
            for (unsigned j = 0; j < power; ++j)
                if (std::abs(x-center(j)) < 66)
                    return j;
        return -1;
    }

    void parameterChanged(uint32_t i, float v) override {
        if (i >= std::size(range) || !std::isfinite(v))
            return;
        values[i] = i == power ? float(convertPower(i,v) >= .5f)
                               : std::clamp(v,range[i].min,range[i].max);
        repaint();
    }

    void change(unsigned i, float v) {
        values[i] = std::clamp(v,range[i].min,range[i].max);
        setParameterValue(i,convertPower(i,values[i]));
        repaint();
    }

    void gesture(unsigned i, float v) {
        editParameter(i,true);
        change(i,v);
        editParameter(i,false);
    }

    bool onMouse(const MouseEvent& e) override {
        if (!e.press) {
            if (drag < 0 || e.button != kMouseButtonLeft)
                return false;
            editParameter(drag,false);
            drag = -1;
            repaint();
            return true;
        }
        const double x = e.pos.getX()/scale(), y = e.pos.getY()/scale();
        const int i = hit(x,y);
        if (drag >= 0 || i < 0)
            return false;
        if (e.button == kMouseButtonRight) {
            gesture(i,range[i].initial);
            return true;
        }
        if (e.button != kMouseButtonLeft)
            return false;
        if (i == power) {
            gesture(i,1.f-values[i]);
        } else {
            drag = i;
            lastY = e.pos.getY();
            editParameter(i,true);
            repaint();
        }
        return true;
    }

    bool onMotion(const MotionEvent& e) override {
        if (drag < 0)
            return false;
        const double delta = (lastY-e.pos.getY()) / ((e.mod & kModifierShift) ? 1600 : 160);
        lastY = e.pos.getY();
        change(drag,values[drag]+delta*range[drag].span());
        return true;
    }

    bool onScroll(const ScrollEvent& e) override {
        const int i = hit(e.pos.getX()/scale(),e.pos.getY()/scale());
        const double delta = e.delta.getY();
        if (drag >= 0 || i < 0 || i == power || delta == 0)
            return false;
        gesture(i,values[i]+range[i].span()*delta*((e.mod & kModifierShift) ? .001 : .01));
        return true;
    }

    void onCairoDisplay(const CairoGraphicsContext& ctx) override {
        cairo_t* cr = ctx.handle;
        cairo_save(cr);
        cairo_scale(cr,scale(),scale());
        cairo_set_source_rgb(cr,.035,.035,.04);
        cairo_paint(cr);
        paint(cr,plate,0,0,1760,510);
        paint(cr,lever,90,297,140,120,int(values[power]),2);
        for (unsigned i = 0; i < power; ++i) {
            cairo_save(cr);
            cairo_translate(cr,center(i),358);
            const double position = (values[i]-range[i].min)/range[i].span();
            cairo_rotate(cr,(position - .5)*4.71238898038469);
            paint(cr,marker,-64,-64,128,128);
            cairo_restore(cr);
        }
        if (drag >= 0) {
            char value[16];
            std::snprintf(value,sizeof(value),drag == 7 ? "%.2f dB" : "%.3f",values[drag]);
            cairo_set_source_rgb(cr,.95,.92,.82);
            cairo_set_font_size(cr,19);
            cairo_text_extents_t ext;
            cairo_text_extents(cr,value,&ext);
            cairo_move_to(cr,center(drag)-ext.width/2-ext.x_bearing,282);
            cairo_show_text(cr,value);
        }
        cairo_restore(cr);
    }

public:
    Editor() {
        setGeometryConstraints(880,255,true,false);
        plate.loadFromPNG(reinterpret_cast<const char*>(panel_png),panel_png_len);
        marker.loadFromPNG(reinterpret_cast<const char*>(pointer_png),pointer_png_len);
        lever.loadFromPNG(reinterpret_cast<const char*>(power_png),power_png_len);
        for (unsigned i = 0; i < std::size(range); ++i)
            values[i] = range[i].initial;
    }
};
}
UI* createUI() { return new Editor; }
END_NAMESPACE_DISTRHO
