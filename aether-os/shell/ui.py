"""Aether shared native desktop components and typed preferences."""
from pathlib import Path
import gi
import performance
import os
import subprocess
import sys
import time
import math
import json
gi.require_version('Gtk','3.0')
gi.require_version('Gdk','3.0')
gi.require_version('Xfconf','0')
from gi.repository import Gtk, Gdk, GdkPixbuf, Gio, GLib, Pango, Xfconf
from functools import lru_cache
Xfconf.init()
BASE=Path(__file__).resolve().parent
ART=BASE/'art'
HARDENED=Path('/etc/aether/hardened').exists()
LIVE='live' in Path('/etc/aether-mode').read_text()
CLOUD=os.getenv("AETHER_CLOUD")=="1"
PALETTE=['#3578f6','#7556e8','#c045d8','#e53f83','#e14c49','#ee8225','#1da563','#089aaf']
WALLS=[('Alpine Glow','alpine.png'),('Tidal','tide.svg'),('Solstice','dunes.png'),('Lagoon','lagoon.svg'),('Petal','petal.svg'),('Iris','iris.svg')]
CFG='aether'
@lru_cache(None)
def channel(name):
    return Xfconf.Channel.get(name)

def get(key,default='',ch=CFG):
    chan=channel(ch)
    if not chan.has_property(key):return default
    return getattr(chan,'get_'+('bool' if type(default)==bool else 'int' if type(default)==int else 'string'))(key,default)

def setval(key,v,ch=CFG,kind=None):
    f=kind or ('bool' if type(v)==bool else 'int' if type(v)==int else 'string')
    return getattr(channel(ch),'set_'+f)(key,v)

def profile():
    return performance.select(get('/performance','auto'),*performance.hardware())

def accent():return get('/accent',PALETTE[0])
def dark():return get('/Net/ThemeName','Adwaita','xsettings')=='Adwaita-dark'

def mode(d):
    setval('/Net/ThemeName','Adwaita-dark' if d else 'Adwaita','xsettings')
    setval('/Net/IconThemeName','Papirus-Dark' if d else 'Papirus','xsettings')
    subprocess.Popen(['gsettings','set','org.gnome.desktop.interface','color-scheme','prefer-dark' if d else 'default'])
    setval('/dark',d)

def wallpaper(path):
    channel_bg=channel('xfce4-desktop')
    bg=set(k for k in channel_bg.get_properties('/backdrop') if k.endswith('/last-image'))
    m=Gdk.Display.get_default()
    for i in range(m.get_n_monitors()):
        name=m.get_default_screen().get_monitor_plug_name(i)
        for j in range(max(6,get('/general/workspace_count',3,'xfwm4'))):
            bg.add(f'/backdrop/screen0/monitor{name}/workspace{j}/last-image')
    for k in bg:channel_bg.set_string(k,str(path))
    setval('/background',str(path))

def current_wall():
    p=Path(get('/background',str(ART/'alpine.png')))
    screen=Gdk.Screen.get_default()
    name=screen.get_monitor_plug_name(0)
    f=Path(get(f'/backdrop/screen0/monitor{name}/workspace0/last-image',str(p),'xfce4-desktop'))
    return f if f.is_file() else ART/'alpine.png'

def css_class(w,name,active=True):
    s=w.get_style_context()
    for n in name.split():
        if active:s.add_class(n)
        else:s.remove_class(n)
    return w

def css_load(css,provider=None):
    if provider is None:
        provider=Gtk.CssProvider()
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),provider,810)
    provider.load_from_data(css.encode())
    return provider

def box(vertical=False,spacing=0,cls='',pad=0):
    b=Gtk.Box(orientation=Gtk.Orientation.VERTICAL if vertical else Gtk.Orientation.HORIZONTAL,spacing=spacing)
    if pad:b.set_border_width(pad)
    return css_class(b,cls)
def put(parent,w,expand=False):
    parent.pack_start(w,expand,expand,0)
    return w

def label(t,cls='',align=0,ell=False):
    w=css_class(Gtk.Label(label=str(t),xalign=align),cls)
    if ell:w.set_ellipsize(Pango.EllipsizeMode.END)
    return w

def click(child,cb,cls='',tip=None):
    b=css_class(Gtk.Button(),cls)
    b.add(child if not isinstance(child,str) else label(child,align=.5))
    if tip:
        b.set_tooltip_text(tip)
        b.get_accessible().set_name(tip)
    b.connect('clicked',lambda *_:cb())
    return b

def scroll(child,h=0):
    w=Gtk.ScrolledWindow()
    w.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC)
    if h:w.set_min_content_height(h)
    w.add(child)
    return w

@lru_cache(64 if profile()=='light' else 160)
def pic(p,size):
    return GdkPixbuf.Pixbuf.new_from_file_at_scale(str(p),size,size,True)
def art(name,size=42):
    return Gtk.Image.new_from_pixbuf(pic(ART/(name+'.svg'),size))
def icon(name,size=22):
    if isinstance(name,str) and name.startswith('app') and (ART/(name+'.svg')).exists():return art(name,size)
    if isinstance(name,Gio.Icon):i=Gtk.Image.new_from_gicon(name,Gtk.IconSize.BUTTON)
    elif name=='aether':i=Gtk.Image.new_from_pixbuf(pic(BASE/'aether.svg',size))
    else:i=Gtk.Image.new_from_icon_name(name,Gtk.IconSize.BUTTON)
    i.set_pixel_size(size)
    return i

@lru_cache(96 if profile()=='light' else 200)
def glyph_data(n,size,color):
    svg=(ART/(n+'.svg')).read_text().replace('stroke="#fff"','stroke="'+color+'"')
    loader=GdkPixbuf.PixbufLoader.new_with_type('svg')
    loader.set_size(size,size)
    loader.write(svg.encode());loader.close()
    return loader.get_pixbuf()
def glyph(n,size=17,color=None):
    color=color or ('#d3d8e7' if dark() else '#535d71')
    return Gtk.Image.new_from_pixbuf(glyph_data(n,size,color))

def tint(w,data):
    c=Gtk.CssProvider()
    c.load_from_data(('*{'+data+'}').encode())
    w.get_style_context().add_provider(c,880)
    return w

def badge(n,c):
    return tint(css_class(glyph(n,16,'#fff'),'badge'),'background-image:linear-gradient(to bottom, alpha(white,0.17),alpha(white,0));background-color:'+c+';')
def size_text(n):
    return f'{n/2**30:.1f} GB' if n>2**30 else f'{n/2**20:.0f} MB'

def launch(cmd,parent=None):
    try:
        if isinstance(cmd,Gio.AppInfo):cmd.launch([],None)
        else:subprocess.Popen([cmd] if isinstance(cmd,str) else cmd,start_new_session=True)
        return True
    except (OSError,GLib.Error) as err:
        dlg=Gtk.MessageDialog(transient_for=parent,message_type=Gtk.MessageType.ERROR,buttons=Gtk.ButtonsType.CLOSE,text=str(err))
        dlg.run();dlg.destroy()
        return False
def command(*args):
    try:
        return subprocess.check_output(args,text=True,stderr=subprocess.DEVNULL,timeout=3).strip()
    except (OSError,subprocess.SubprocessError):return ''

def toggled(win):
    if win.is_maximized():win.unmaximize()
    else:win.maximize()
def drag(win,child):
    handle=Gtk.EventBox()
    handle.set_visible_window(False)
    handle.add(child)
    def press(_,event):
        if event.button==1:
            if event.type==Gdk.EventType.DOUBLE_BUTTON_PRESS:toggled(win)
            else:win.begin_move_drag(1,int(event.x_root),int(event.y_root),event.time)
    handle.connect('button-press-event',press)
    return handle

def traffic(win,minimize=None):
    controls=box(False,2,'traffic-group')
    for color,tip,symbol,callback in [
        ('red','Close','×',win.close), ('yellow','Minimize','−',minimize or win.iconify),
        ('green','Maximize or restore','+',lambda:toggled(win))]:
        button=put(controls,click(symbol,callback,'traffic '+color,tip))
        button.set_valign(Gtk.Align.CENTER)
    return controls

def prepare(win,name,width,height):
    css_class(win,'aether')
    win.set_title(name)
    win.set_titlebar(css_class(Gtk.Box(),'cap'))
    win.set_position(Gtk.WindowPosition.CENTER)
    geo=Gdk.Display.get_default().get_monitor(0).get_workarea()
    win.set_default_size(min(geo.width-24,width),min(geo.height-12,height))

def sidebar_title(rail,win,name):
    header=put(rail,box(False,12,pad=15))
    put(header,traffic(win))
    put(header,drag(win,label(name,'app-title',ell=True)),True)
    return header

class SplitView:
    """Use one pane at a time when the window is tiled or narrow."""
    def __init__(self,win,rail,main,header,title):
        self.rail=rail
        self.main=main
        self.compact=None
        self.small=put(header,traffic(win))
        self.drawer=put(header,click(glyph('PanelLeft',18),self.toggle,'round','Toggle sidebar'))
        self.title=label(title,'heading',ell=True)
        put(header,drag(win,self.title),True)
        win.connect('size-allocate',self.resize)

    def resize(self,win,allocation):
        compact=allocation.width<760
        if self.compact!=compact:
            self.compact=compact
            self.show_sidebar(not compact)

    def show_sidebar(self,visible):
        self.rail.set_hexpand(bool(self.compact and visible))
        self.rail.get_parent().set_child_packing(self.rail,bool(self.compact and visible),True,0,Gtk.PackType.START)
        self.rail.set_visible(visible)
        self.small.set_visible(not visible)
        self.main.set_visible(not (visible and self.compact))

    def toggle(self):
        self.show_sidebar(not self.rail.get_visible())

    def detail(self):
        if self.compact:self.show_sidebar(False)

    def shortcuts(self,win,event,search):
        if event.state&Gdk.ModifierType.CONTROL_MASK:
            if event.keyval==Gdk.KEY_w:
                win.close()
                return True
            if event.keyval==Gdk.KEY_f:
                if search.is_ancestor(self.rail):self.show_sidebar(True)
                else:self.detail()
                search.grab_focus()
                return True
        if event.keyval==Gdk.KEY_Escape:
            if search.get_text():search.set_text('')
            elif self.compact and self.rail.get_visible():self.detail()
            else:return False
            return True
        return False

def skin(provider=None):
    colors=['#f5f7fd','#192441','#566482','#e3edff','#f1ebff','#ffffff','#dce3f1','#e9eef9','#dce5fa']
    if dark():colors=['#181b26','#f2f4fb','#a7b1cd','#202c43','#292439','#272b3b','#373c50','#383f54','#424963']
    defs=dict(zip('base text muted side side2 card edge pill hover'.split(),colors))
    defs['tone']=accent()
    # Preserve contrast with white labels even for light accent swatches.
    defs['strong']='shade(@tone,.76)'
    defs['ink']='mix(@tone,@text,.46)'
    defs['shadow']={'light':'0 0 0 0 transparent','balanced':'0 7px 15px alpha(#090a2a,.36)',
                    'quality':'0 14px 32px alpha(#090a2a,.34)'}[profile()]
    if not get('/general/show_frame_shadow',True,'xfwm4'):
        defs['shadow']='0 0 0 0 transparent'
    return css_load(''.join(f'@define-color {k} {v};\n' for k,v in defs.items() if k!="shadow")+(BASE/'style.css').read_text().replace('0 14px 32px alpha(#090a2a,.34)',defs['shadow']),provider)

def appear(widget,duration=155):
    """Frame-clock fade. Skip missed frames and respect reduced motion."""
    previous=getattr(widget,'_fade_id',0)
    if previous:
        widget.remove_tick_callback(previous)
        widget._fade_id=0
    mode_name=profile()
    if mode_name=='balanced':duration=min(duration,120)
    if mode_name=='light' or not Gtk.Settings.get_default().get_property('gtk-enable-animations') or not get('/Gtk/EnableAnimations',True,'xsettings'):
        widget.set_opacity(1);return
    begin=GLib.get_monotonic_time()
    widget.set_opacity(.68)
    def frame(w,clock):
        t=min(1,max(0,(GLib.get_monotonic_time()-begin)/(duration*1000)))
        w.set_opacity(1-.32*(1-t)**3)
        if t>=1:w._fade_id=0
        return t<1
    widget._fade_id=widget.add_tick_callback(frame)


def context_menu():
    """Build a native menu with compositor-aware styling and a short entrance."""
    menu=css_class(Gtk.Menu(),'aether-context-menu')
    def mapped(widget):
        popup=widget.get_toplevel()
        if isinstance(popup,Gtk.Window):
            css_class(popup,'context-popup')
        glass=profile()!='light' and widget.get_screen().is_composited() and get('/translucent',True)
        css_class(widget,'solid',not glass)
        if glass:
            appear(widget,105)
        else:
            widget.set_opacity(1)
    menu.connect('map',mapped)
    return menu
