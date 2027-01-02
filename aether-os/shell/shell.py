#!/usr/bin/python3
"""Desktop dock, native task switcher and workspace controls."""
from ui import *
import ctypes as ct
gi.require_version('Wnck','3.0')
gi.require_version('GdkX11','3.0')
from gi.repository import Wnck,GdkX11
from home import Launcher
from menu import MenuBar

PINS=[
 ('Files','appFolderClosed','aether-files','aether-files'),
 ('Firefox','firefox','firefox-esr','firefox'),
 ('Editor','appSquarePen','mousepad','mousepad'),
 ('Photos','appImage','ristretto','ristretto'),
 ('Calculator','appCalculator','aether-calculator','calculator'),
 ('Task Manager','appActivity','aether-activity','aether-activity'),
 ('Terminal','appTerminal','xfce4-terminal','terminal'),
 ('App Store','appStore','aether-store','aether-store'),
 ('Settings','appSettings','aether-settings','aether-settings'),
]

def timestamp():
    return GdkX11.x11_get_server_time(Gdk.get_default_root_window())

def reserve(win,height,top=False):
    # Announce the dock work area to Xfwm using the standard EWMH property.
    xlib=ct.CDLL('libX11.so.6')
    xlib.XOpenDisplay.restype=ct.c_void_p
    display=ct.c_void_p(xlib.XOpenDisplay(None))
    if not display:return
    prop=xlib.XInternAtom(display,b'_NET_WM_STRUT',0)
    dims=(ct.c_ulong*4)(0,0,height if top else 0,0 if top else height)
    xlib.XChangeProperty(display,ct.c_ulong(win.get_window().get_xid()),prop,6,32,0,dims,4)
    xlib.XCloseDisplay(display)

def shadows(w):
    # GTK draws its own shadow inside its X window. Include those margins
    # when positioning it so the visible window fills the snap rectangle.
    lib=ct.CDLL('libX11.so.6')
    lib.XOpenDisplay.restype=ct.c_void_p
    d=ct.c_void_p(lib.XOpenDisplay(None))
    blank=(0,0,0,0)
    if not d:return blank
    values=ct.POINTER(ct.c_ulong)()
    try:
        prop=lib.XInternAtom(d,b'_GTK_FRAME_EXTENTS',1)
        if not prop:return blank
        typ,count,left=ct.c_ulong(),ct.c_ulong(),ct.c_ulong()
        bits=ct.c_int()
        rc=lib.XGetWindowProperty(d,ct.c_ulong(w.get_xid()),prop,0,4,0,6,ct.byref(typ),ct.byref(bits),ct.byref(count),ct.byref(left),ct.byref(values))
        if rc or count.value!=4 or bits.value!=32:return blank
        return tuple(min(120,v) for v in values[:4])
    finally:
        if values:lib.XFree(values)
        lib.XCloseDisplay(d)

def winicon(w,size):
    p=w.get_icon()
    if p is None:return icon('application-x-executable',size)
    return Gtk.Image.new_from_pixbuf(p.scale_simple(size,size,GdkPixbuf.InterpType.BILINEAR))

class Shell(Gtk.Application):
    def __init__(self):
        super().__init__(application_id='org.aether.Shell')
        self.dock=None
        self.pending=False
        self.reserved=-1
        self.task=None
        self.launcher=None
        self.matches={}
        self.current=None
        self.title=''
    def do_activate(self):
        if self.dock:return
        self.provider=skin()
        self.screen=Wnck.Screen.get_default()
        self.screen.force_update()
        self.dock=d=Gtk.ApplicationWindow(application=self,title='Aether Dock')
        d.set_type_hint(Gdk.WindowTypeHint.DOCK)
        d.set_decorated(False)
        d.set_resizable(False)
        d.set_accept_focus(False)
        d.set_skip_taskbar_hint(True)
        d.set_skip_pager_hint(True)
        d.stick();d.set_keep_above(True)
        if d.get_screen().get_rgba_visual():d.set_visual(d.get_screen().get_rgba_visual())
        self.bar=box(False,4,'dock')
        d.add(self.bar)
        css_class(d,'float')
        d.connect('size-allocate',self.place)
        d.get_screen().connect('size-changed',self.queue)
        for event in ['window-opened','window-closed','active-workspace-changed','workspace-created','workspace-destroyed']:
            self.screen.connect(event,self.queue)
        self.indicators=[]
        self.screen.connect('active-window-changed',self.focus_changed)
        for name,callback in [('home',self.home),('tasks',self.tasks),('show',self.reveal),('settings',self.open_settings)]:
            action=Gio.SimpleAction.new(name,None)
            action.connect('activate',lambda a,p,f=callback:f())
            self.add_action(action)
        channel(CFG).connect('property-changed',self.preference)
        self.draw_dock()
        d.show_all()
        self.place(d,d.get_allocation())
        self.menubar=MenuBar(self,reserve)
        appear(d)
    def focus_changed(self,*_):
        active=self.screen.get_active_window()
        for dot,windows in self.indicators:
            focused=active in windows
            dot.set_size_request(12 if focused else 5,4)
            css_class(dot,'active',focused)
            css_class(dot,'running',not focused)

    def preference(self,chan,key,val):
        if key in ('/performance','/accent','/dark'):
            skin(self.provider)
            if self.launcher:self.launcher.refresh()
        if key in ('/performance','/accent','/dark','/dock-size','/translucent','/running'):
            self.queue()
    def place(self,widget,allocation):
        geo=Gdk.Display.get_default().get_monitor(0).get_geometry()
        widget.move(geo.x+(geo.width-allocation.width)//2,geo.y+geo.height-allocation.height-10)
        height=allocation.height+19
        if widget.get_window() and height!=self.reserved and height>45:
            self.reserved=height
            reserve(widget,height)
    def queue(self,*args):
        if not self.pending:
            self.pending=True
            GLib.timeout_add(32,self.draw_dock)
    def windows(self,all_spaces=False):
        ws=self.screen.get_active_workspace()
        return [w for w in self.screen.get_windows() if not w.is_skip_tasklist() and w.get_name() not in ('Task view','Aether Home','Aether Dock') and (all_spaces or w.is_on_workspace(ws))]
    def match(self,name,windows=None):
        return [w for w in (self.windows(True) if windows is None else windows) if name in ((w.get_class_group_name() or "")+' '+(w.get_class_instance_name() or '')).lower() or (name=='aether-settings' and w.get_name()=='Settings')]
    def draw_dock(self):
        self.pending=False
        if self.task and self.task.get_visible():
            signature=self.signature()
            if signature!=self.current:self.render()
        active=self.screen.get_active_window()
        windows=self.windows(True)
        self.indicators.clear()
        for item in self.bar.get_children():item.destroy()
        css_class(self.bar,'solid',profile()=='light' or not get('/translucent',True))
        desk=Gdk.Display.get_default().get_monitor(0).get_geometry()
        size=min(get('/dock-size',44),max(26,desk.width//13-14))
        def add(img,title,cb,running=False,focused=False):
            v=box(True,3)
            put(v,img)
            dot=put(v,box(cls='dot'))
            dot.set_size_request(12 if focused else 5,4)
            dot.set_halign(Gtk.Align.CENTER)
            if running:
                self.indicators.append((dot,running))
                css_class(dot,'active' if focused else 'running')
            b=put(self.bar,click(v,cb,'dockitem',title))
            b.set_can_focus(False)
            return b
        add(icon('aether',size),'Aether Home',self.home)
        add(art('appPanelsTopLeft',size),'Task view',self.tasks)
        def divider():
            sep=put(self.bar,Gtk.Separator(orientation=Gtk.Orientation.VERTICAL))
            sep.set_margin_top(6);sep.set_margin_bottom(10);sep.set_margin_start(2);sep.set_margin_end(2)
        divider()
        pinned=set()
        for title,ic,cmd,name in PINS:
            matches=self.match(name,windows)
            pinned.update(matches)
            b=add(icon(ic,size),title,lambda c=cmd,m=matches:self.activate(c,m),matches,active in matches)
            b.connect('button-press-event',self.pin_press,cmd,matches)
        if get('/running',True):
            other=[w for w in self.windows() if w not in pinned]
            for w in other[:max(0,desk.width//(size+18)-11)]:
                add(winicon(w,size),w.get_name(),lambda win=w:self.activate(None,[win]),[w],active==w)
        divider()
        add(art('appTrash2',size),'Trash',lambda:launch(['thunar','trash:///']))
        self.bar.show_all()
        return False
    def pin_press(self,b,event,cmd,matches):
        if event.button not in (2,3):return False
        menu=context_menu()
        entries=[('ExternalLink','Open',lambda:launch(cmd))]
        entries += [('LayoutGrid',w.get_name()[:48],lambda win=w:self.focus(win)) for w in matches]
        if matches:
            entries.append(('X','Close all windows',lambda:[w.close(timestamp()) for w in matches]))
        for name,title,callback in entries:
            item=Gtk.MenuItem()
            if title == 'Close all windows' and name == 'X':
                menu.append(Gtk.SeparatorMenuItem())
            line=box(False,7)
            put(line,glyph(name,14))
            text=label(title,ell=True)
            text.set_max_width_chars(34)
            put(line,text,True)
            item.add(line)
            item.connect('activate',lambda _,cb=callback:cb())
            menu.append(item)
        self.menu=menu
        menu.show_all()
        menu.popup_at_widget(b,Gdk.Gravity.NORTH,Gdk.Gravity.SOUTH,event)
        return True
    def activate(self,cmd,matches):
        if self.launcher:self.launcher.close()
        if self.task:self.task.hide()
        if not matches:
            if cmd:launch(cmd)
        elif len(matches)>1:self.tasks()
        elif matches[0].is_active():matches[0].minimize()
        else:self.focus(matches[0])
    def open_settings(self):
        if self.launcher:self.launcher.close()
        if self.task:self.task.hide()
        matches=self.match('aether-settings')
        if matches:self.focus(matches[0])
        else:launch('aether-settings')
    def focus(self,w):
        if self.task:self.task.hide()
        ts=timestamp()
        if w.get_workspace():w.get_workspace().activate(ts)
        if w.is_minimized():w.unminimize(ts)
        w.activate(ts)
    def reveal(self):
        if self.task:self.task.hide()
        self.screen.toggle_showing_desktop(not self.screen.get_showing_desktop())
    def home(self):
        if self.task:self.task.hide()
        if self.launcher and self.launcher.win.get_visible():
            self.launcher.close();return
        if not self.launcher:self.launcher=Launcher(self)
        self.launcher.open()
    def tasks(self):
        if self.launcher:self.launcher.close()
        if not self.task:
            self.task=win=Gtk.ApplicationWindow(application=self,title='Task view')
            prepare(win,'Task view',788,483)
            win.set_icon(pic(ART/'appPanelsTopLeft.svg',48))
            win.set_skip_taskbar_hint(True)
            win.set_keep_above(True)
            win.stick()
            win.connect('key-press-event',lambda _,e:win.hide() if e.keyval==Gdk.KEY_Escape else False)
            win.connect('delete-event',lambda *_:win.hide() or True)
            self.area=box(True,17,pad=22)
            win.add(self.area)
        self.render()
        self.task.show_all()
        self.task.present()
        appear(self.task)
    def signature(self):
        return (self.screen.get_workspace_count(),self.screen.get_active_workspace().get_number(),tuple((w.get_xid(),w.get_workspace().get_number() if w.get_workspace() else -1) for w in self.windows(True)))
    def render(self):
        self.current=self.signature()
        for w in self.area.get_children():w.destroy()
        bar=put(self.area,box(False,14))
        put(bar,traffic(self.task,self.task.hide))
        put(bar,drag(self.task,label('Task view','heading',ell=True)),True)
        put(bar,click('Show desktop',self.reveal,'action'))
        row=put(self.area,box(False,9))
        ws=self.screen.get_active_workspace()
        n=self.screen.get_workspace_count()
        for i in range(n):
            space=self.screen.get_workspace(i)
            a=box(True,5,pad=11)
            count=sum(1 for w in self.windows(True) if w.is_on_workspace(space))
            put(a,label('Desktop '+str(i+1),'bold',.5))
            put(a,label(f'{count} window'+('' if count==1 else 's'),'sub',.5))
            b=put(row,click(a,lambda s=space:self.change(s),'space'),True)
            if ws==space:css_class(b,'here')
        if n<6:put(row,click(glyph('Plus'),self.add_space,'round','Add desktop'))
        actions=put(self.area,box(False,7))
        put(actions,label('Open windows','group'),True)
        windows=self.windows()
        tile=put(actions,click('Tile windows',lambda:self.arrange(windows[:4]),'action','Arrange up to four windows'))
        tile.set_sensitive(len(windows)>=2)
        rows=box(True,5)
        put(self.area,scroll(rows),True)
        if not windows:
            put(rows,label('No open windows on this desktop','note',.5),True)
        for w in windows:
            line=put(rows,box(False,6,'card',9))
            title=box(False,10,pad=5)
            put(title,winicon(w,30))
            put(title,label(w.get_name(),'medium',ell=True),True)
            put(line,click(title,lambda win=w:self.focus(win),'jump','Switch to window'),True)
            for sym,tip,fn in [
                ('PanelLeft','Snap left',lambda w=w:self.snap(w,0)),
                ('PanelRight','Snap right',lambda w=w:self.snap(w,1)),
                ('Maximize','Maximize or restore',lambda w=w:self.maximize(w)),
                ('Minus','Minimize',lambda w=w:self.minimize(w)),
            ]:put(line,click(glyph(sym),fn,'round',tip))
            if n>1:
                menu=Gtk.ComboBoxText()
                for i in range(n):menu.append_text('Desktop '+str(i+1))
                menu.set_active(ws.get_number())
                menu.set_tooltip_text('Move to desktop')
                menu.connect('changed',lambda d,win=w:self.move(win,d.get_active()))
                put(line,menu)
            put(line,click(glyph('X'),lambda w=w:self.close_window(w),'round','Close window'))
        self.area.show_all()
    def refresh(self):
        if self.task.get_visible():self.render()
        self.queue()
        return False
    def close_window(self,w):
        w.close(timestamp())
        self.task.hide()
    def move(self,w,i):
        w.move_to_workspace(self.screen.get_workspace(i))
        GLib.timeout_add(240,self.refresh)
    def add_space(self):
        n=self.screen.get_workspace_count()
        if n<6:
            self.screen.change_workspace_count(n+1)
            GLib.timeout_add(350,self.refresh)
    def change(self,ws):
        ws.activate(timestamp())
        GLib.timeout_add(250,self.refresh)
    def minimize(self,w):
        w.minimize()
        self.task.hide()
    def maximize(self,w):
        self.focus(w)
        if w.is_maximized():w.unmaximize()
        else:w.maximize()
    def snap(self,w,side):
        self.focus(w)
        self.resize(w,side,0,2,1)
    def arrange(self,wins):
        if not wins:return
        self.focus(wins[0])
        for i,w in enumerate(wins):
            rows=1 if len(wins)==2 or (len(wins)==3 and i==0) else 2
            self.resize(w,1 if len(wins)==3 and i else i%2,i//2,2,rows)
    def resize(self,w,x,y,cols,rows):
        m=Gdk.Display.get_default().get_monitor(0)
        r=m.get_workarea()
        if w.is_maximized():w.unmaximize()
        def apply():
            sw,sh=r.width//cols,r.height//rows
            l,right,t,b=shadows(w)
            mask=Wnck.WindowMoveResizeMask
            w.set_geometry(Wnck.WindowGravity.STATIC,mask.X|mask.Y|mask.WIDTH|mask.HEIGHT,r.x+x*sw+5-l,r.y+y*sh+5-t,sw-10+l+right,sh-10+t+b)
            return False
        GLib.timeout_add(150,apply)

if __name__=='__main__':
    GLib.set_prgname('aether-shell')
    Shell().run()
