"""Aether's system-wide menu bar. Commands operate on the focused X11 window."""
from ui import *
from datetime import datetime
from zoneinfo import ZoneInfo
import psutil
import cairo


BAR_HEIGHT = 27
OPTIONAL = (
    ('Help', 850), ('Go', 760), ('View', 680), ('File', 610),
    ('Network', 810), ('Volume', 740), ('Search apps', 510),
)

class MenuBar:
    def __init__(self,shell,reserve):
        self.shell=shell
        self.reserve=reserve
        self.active=None
        self.popup=None
        self.width=0
        self.translucent=False
        self.backdrop=None
        self.backdrop_key=None
        self.win=w=Gtk.ApplicationWindow(application=shell,title='Aether menu bar')
        w.set_type_hint(Gdk.WindowTypeHint.DOCK)
        w.set_decorated(False)
        w.set_resizable(False)
        w.set_accept_focus(False)
        w.set_skip_taskbar_hint(True)
        w.set_skip_pager_hint(True)
        w.stick();w.set_keep_above(True)
        if w.get_screen().get_rgba_visual():w.set_visual(w.get_screen().get_rgba_visual())
        css_class(w,'float')
        self.row=r=box(False,1,'menuline')
        overlay=Gtk.Overlay()
        self.frost=Gtk.DrawingArea()
        self.frost.connect('draw',self.draw_backdrop)
        overlay.add(self.frost)
        overlay.add_overlay(r)
        w.add(overlay)
        self.items={}
        def button(name,child,callback):
            b=put(r,click(child,lambda:callback(b),'barbtn',name if not isinstance(child,str) else None))
            self.items[name]=b
            b.set_can_focus(False)
            if not isinstance(child,str): b.set_tooltip_text(name)
        button('Aether',art('Mark',18),self.system)
        self.title=label('Desktop','bold',ell=True)
        self.title.set_max_width_chars(20)
        button('Application',self.title,self.application)
        for name,fn in [('File',self.file),('View',self.view),('Go',self.go),('Window',self.windows),('Help',self.help)]:
            button(name,name,fn)
        button('More menus',glyph('Ellipsis',14,'white'),self.overflow)
        put(r,box(),True)
        button('Network',glyph('Network',14,'white'),self.network)
        button('Volume',glyph('Volume2',14,'white'),lambda b:launch('pavucontrol'))
        button('Search apps',glyph('Search',14,'white'),self.search)
        button('Control Center',glyph('SlidersHorizontal',14,'white'),self.controls)
        self.date=label('','bar-clock',ell=True)
        self.date.set_max_width_chars(22)
        button('Calendar',self.date,self.calendar)
        self.tick()
        w.show_all()
        self.layout()
        self.update()
        w.get_screen().connect('size-changed',self.layout)
        w.get_screen().connect('composited-changed',self.layout)
        channel(CFG).connect('property-changed',self.preferences)
        channel('xfce4-desktop').connect('property-changed',lambda *_:self.invalidate_backdrop())
        channel('xfce4-panel').connect('property-changed',lambda *_:self.tick())
        self.screen=shell.screen
        self.screen.connect('active-window-changed',self.update)
        GLib.timeout_add_seconds(1,self.tick)
    def preferences(self,channel_,key,value):
        if key == '/glass' or key.startswith('/show-'):
            self.layout()
        elif key == '/background':
            self.invalidate_backdrop()

    def invalidate_backdrop(self):
        self.backdrop_key=None
        self.frost.queue_draw()

    def draw_backdrop(self,widget,cr):
        if not self.translucent:
            return False
        geo=Gdk.Display.get_default().get_monitor(0).get_geometry()
        key=(geo.width,geo.height)
        if key != self.backdrop_key:
            self.backdrop_key=key
            try:
                self.backdrop=GdkPixbuf.Pixbuf.new_from_file_at_scale(
                    str(current_wall()),max(16,geo.width//24),max(10,geo.height//24),False)
            except GLib.Error:
                self.backdrop=None
        if self.backdrop:
            # Stretch a low resolution wallpaper sample with bilinear filtering.
            # GTK only paints the visible strip, even while menus are moving.
            cr.save()
            cr.scale(geo.width/self.backdrop.get_width(),geo.height/self.backdrop.get_height())
            Gdk.cairo_set_source_pixbuf(cr,self.backdrop,0,0)
            cr.get_source().set_filter(cairo.FILTER_BILINEAR)
            cr.paint()
            cr.restore()
        return False

    def layout(self,*_):
        geo=Gdk.Display.get_default().get_monitor(0).get_geometry()
        self.width=width=geo.width
        self.overflow_items=[]
        for name,limit in OPTIONAL:
            enabled=get('/show-'+name.split()[0],True)
            self.items[name].set_visible(enabled and width>=limit)
            if enabled and width<limit:
                self.overflow_items.append(name)
        self.items['More menus'].set_visible(bool(self.overflow_items))
        self.title.set_max_width_chars(18 if width>=960 else 10 if width>=500 else 7)
        self.date.set_max_width_chars(22 if width>=610 else 6)
        css_class(self.row,'compact',width<610)
        self.translucent=get('/glass',True) and self.win.get_screen().is_composited()
        css_class(self.row,'opaque',not self.translucent)
        self.frost.queue_draw()
        self.win.set_size_request(width,BAR_HEIGHT)
        self.win.resize(width,BAR_HEIGHT)
        self.win.move(geo.x,geo.y)
        self.reserve(self.win,BAR_HEIGHT,True)
        self.tick()

    def overflow(self,b):
        callbacks={'Help':self.help,'Go':self.go,'View':self.view,'File':self.file,
                   'Network':self.network,'Volume':lambda _:launch('pavucontrol'),
                   'Search apps':self.search}
        self.menu(b,[(name,lambda fn=callbacks[name]:GLib.idle_add(fn,b))
                     for name in self.overflow_items])

    def tick(self):
        c='xfce4-panel';k='/plugins/plugin-10/'
        try:tz=ZoneInfo(get(k+'timezone','UTC',c) or 'UTC')
        except (ValueError,KeyError):tz=ZoneInfo('UTC')
        fmt=get(k+'digital-time-format','%a %e %b   %H:%M',c)
        if self.width<610:
            fmt='%H:%M'
        s=datetime.now(tz).strftime(fmt.replace('%e','%d'))
        if self.date.get_text()!=s:self.date.set_text(s)
        return True
    def update(self,*_):
        win=self.shell.screen.get_active_window()
        self.active=win if win in self.shell.windows() else None
        title='Desktop'
        if self.active:
            app=(win.get_class_group_name() or '').lower()
            title={'aether-files':'Files','thunar':'Files','mousepad':'Editor','ristretto':'Photos','xfce4-terminal':'Terminal','aether-store':'App Store','aether-settings':'Settings','firefox':'Firefox','firefox-esr':'Firefox','aether-activity':'Task Manager','aether-power':'Power options','gnome-calculator':'Calculator','org.gnome.calculator':'Calculator'}.get(app,win.get_application().get_name() if win.get_application() else win.get_name())
            if not title or win.get_name() in ('Settings','Task Manager','Calculator','App Store'):title=win.get_name()
        self.title.set_text(title)
    def menu(self,b,rows):
        m=Gtk.Menu()
        css_class(m,'sheet')
        for row in rows:
            if row is None:m.append(Gtk.SeparatorMenuItem());continue
            text,action=row
            item=Gtk.MenuItem()
            t=label(text,ell=True); t.set_max_width_chars(40)
            item.add(t)
            if not action:item.set_sensitive(False)
            else:item.connect('activate',lambda _,fn=action:fn())
            m.append(item)
        self.popup=m
        m.show_all()
        m.popup_at_widget(b,Gdk.Gravity.SOUTH_WEST,Gdk.Gravity.NORTH_WEST,Gtk.get_current_event())
        appear(m)
    def system(self,b):
        self.menu(b,[('About Aether',lambda:launch('xfce4-about')),('System Settings…',self.shell.open_settings),('App Store…',lambda:launch('aether-store')),None,('Task View',self.shell.tasks),('Task Manager',lambda:launch('aether-activity')),None,('Sign Out or Shut Down…',lambda:launch('aether-power'))])
    def application(self,b):
        w=self.active
        rows=[('System Settings…',self.shell.open_settings),('Applications',self.shell.home)]
        if w:rows.extend([None,('Hide '+self.title.get_text(),w.minimize),('Close Window',lambda:self.shell.close_window(w))])
        self.menu(b,rows)
    def file(self,b):
        w=self.active
        self.menu(b,[('New File Manager Window',lambda:launch('aether-files')),('New Text Document',lambda:launch('mousepad')),('New Terminal',lambda:launch('xfce4-terminal')),None,('Close Window',(lambda:self.shell.close_window(w)) if w else None)])
    def view(self,b):
        self.menu(b,[('Show Desktop',self.shell.reveal),('Task View',self.shell.tasks),None,('Display Settings…',lambda:launch('xfce4-display-settings')),('Appearance…',self.shell.open_settings)])
    def go(self,b):
        self.menu(b,[(n,lambda p=p:launch(['aether-files',p])) for n,p in [('Home',str(Path.home()))]+[(i,str(Path.home()/i)) for i in ['Documents','Downloads','Pictures','Music','Videos']]+[('Trash','trash:///')]])
    def windows(self,b):
        w=self.active;s=self.shell
        rows=[('Task View',s.tasks)]
        if w:rows+=[('Minimize',w.minimize),('Restore' if w.is_maximized() else 'Maximize',lambda:s.maximize(w)),('Tile Left',lambda:s.snap(w,0)),('Tile Right',lambda:s.snap(w,1))]
        wins=s.windows(True)
        if wins:rows+=[None]+[(('✓  ' if win==w else '')+win.get_name(),lambda v=win:s.focus(v)) for win in wins]
        self.menu(b,rows)
    def help(self,b):
        self.menu(b,[('Aether Guide',lambda:launch(['mousepad',str(BASE/'Guide.txt')])),('Keyboard Shortcuts…',lambda:launch('xfce4-keyboard-settings'))])
    def network(self,b):
        adapters=[i for i,d in psutil.net_if_stats().items() if i!='lo' and d.isup]
        self.menu(b,[(', '.join(adapters) or 'Offline',None),('Network Settings…',lambda:launch('nm-connection-editor'))])
    def search(self,b):
        if self.shell.launcher and self.shell.launcher.win.get_visible():self.shell.launcher.search.grab_focus()
        else:self.shell.home()
    def calendar(self,b):
        self.pop(b,Gtk.Calendar())
    def pop(self,b,child):
        p=Gtk.Window(title='Quick controls')
        p.set_type_hint(Gdk.WindowTypeHint.DIALOG)
        p.set_skip_taskbar_hint(True);p.set_skip_pager_hint(True)
        p.set_keep_above(True)
        p.set_decorated(False);p.set_resizable(False)
        visual=p.get_screen().get_rgba_visual()
        if visual:
            p.set_visual(visual)
        css_class(p,'float')
        surface=box(True,0,'system-flyout',10)
        put(surface,child)
        p.add(surface)
        self.popup=p
        p.connect('focus-out-event',lambda *_:p.destroy())
        p.connect('key-press-event',lambda _,e:p.destroy() if e.keyval==Gdk.KEY_Escape else False)
        p.show_all()
        geo=Gdk.Display.get_default().get_monitor(0).get_geometry()
        p.move(geo.x+geo.width-p.get_size()[0]-10,geo.y+BAR_HEIGHT+6)
        p.present()
        appear(p)
    def controls(self,b):
        card=box(True,7,pad=4)
        put(card,label('Control Center','large'))
        for title,symbol,ch,k,default in [('Do Not Disturb','Moon','xfce4-notifyd','/do-not-disturb',False),('Animations','Zap','xsettings','/Gtk/EnableAnimations',True),('Translucent Bar','PanelTop',CFG,'/glass',True)]:
            row=put(card,box(False,10,pad=3))
            put(row,glyph(symbol));put(row,label(title),True)
            sw=put(row,css_class(Gtk.Switch(),'switch'))
            sw.set_active(get(k,default,ch))
            sw.connect('notify::active',lambda s,_,c=ch,key=k:setval(key,s.get_active(),c))
        def settings():
            self.popup.destroy()
            self.shell.open_settings()
        put(card,click('System Settings…',settings,'action'))
        self.pop(b,card)
