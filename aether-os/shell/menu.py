"""Aether's system-wide menu bar. Commands operate on the focused X11 window."""
from ui import *
from datetime import datetime
from zoneinfo import ZoneInfo
import psutil

class MenuBar:
    def __init__(self,shell,reserve):
        self.shell=shell
        self.reserve=reserve
        self.active=None
        self.popup=None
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
        self.row=r=box(False,0,'menuline')
        w.add(r)
        self.items={}
        def button(name,child,callback):
            b=put(r,click(child,lambda:callback(b),'barbtn',name if not isinstance(child,str) else None))
            self.items[name]=b
            b.set_can_focus(False)
        button('Aether',art('Mark',23),self.system)
        self.title=label('Desktop','bold',ell=True)
        self.title.set_max_width_chars(20)
        button('Application',self.title,self.application)
        for name,fn in [('File',self.file),('View',self.view),('Go',self.go),('Window',self.windows),('Help',self.help)]:
            button(name,name,fn)
        put(r,box(),True)
        button('Network',glyph('Network',16,'white'),self.network)
        button('Volume',glyph('Volume2',17,'white'),lambda b:launch('pavucontrol'))
        button('Search apps',glyph('Search',17,'white'),self.search)
        button('Control Center',glyph('SlidersHorizontal',18,'white'),self.controls)
        self.date=label('')
        button('Calendar',self.date,self.calendar)
        self.clock_timer=0
        self.tick()
        w.show_all()
        self.layout()
        self.update()
        w.get_screen().connect('size-changed',self.layout)
        channel(CFG).connect('property-changed',lambda *_:self.layout())
        channel('xfce4-panel').connect('property-changed',lambda *_:self.tick())
        self.screen=shell.screen
        self.screen.connect('active-window-changed',self.update)
    def layout(self,*_):
        geo=Gdk.Display.get_default().get_monitor(0).get_geometry()
        width=geo.width
        for name,limit in [('Go',890),('Help',815),('File',765),('View',700),('Volume',860),('Network',930),('Search apps',660)]:
            self.items[name].set_visible(width>=limit and get('/show-'+name.split()[0],True))
        self.title.set_max_width_chars(18 if width>=960 else 10)
        css_class(self.row,'opaque',profile()=='light' or not get('/glass',True))
        self.win.set_size_request(width,34)
        self.win.move(geo.x,geo.y)
        self.reserve(self.win,34,True)
    def tick(self):
        c='xfce4-panel';k='/plugins/plugin-10/'
        try:tz=ZoneInfo(get(k+'timezone','UTC',c) or 'UTC')
        except (ValueError,KeyError):tz=ZoneInfo('UTC')
        fmt=get(k+'digital-time-format','%a %e %b   %H:%M',c)
        now=datetime.now(tz)
        s=now.strftime(fmt.replace('%e','%d'))
        if self.date.get_text()!=s:self.date.set_text(s)
        if self.clock_timer:GLib.source_remove(self.clock_timer)
        # Unknown custom formats may include seconds.
        step=60 if fmt in ('%a %e %b   %H:%M','%a %e %b   %I:%M %p','%H:%M') else 1
        delay=(step-now.second%step)*1000-now.microsecond//1000
        def wake():
            self.clock_timer=0
            self.tick()
            return False
        self.clock_timer=GLib.timeout_add(delay,wake)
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
        p.set_visual(p.get_screen().get_rgba_visual())
        p.add(child)
        self.popup=p
        p.connect('focus-out-event',lambda *_:p.destroy())
        p.connect('key-press-event',lambda _,e:p.destroy() if e.keyval==Gdk.KEY_Escape else False)
        p.show_all()
        geo=Gdk.Display.get_default().get_monitor(0).get_geometry()
        p.move(geo.x+geo.width-p.get_size()[0]-10,geo.y+40)
        p.present()
        appear(p)
    def controls(self,b):
        card=box(True,10,pad=14)
        put(card,label('Control Center','large'))
        for title,symbol,ch,k,default in [('Do Not Disturb','Moon','xfce4-notifyd','/do-not-disturb',False),('Animations','Zap','xsettings','/Gtk/EnableAnimations',True),('Translucent Bar','PanelTop',CFG,'/glass',True)]:
            row=put(card,box(False,12,pad=4))
            put(row,glyph(symbol));put(row,label(title),True)
            sw=put(row,css_class(Gtk.Switch(),'switch'))
            sw.set_active(get(k,default,ch))
            sw.connect('notify::active',lambda s,_,c=ch,key=k:setval(key,s.get_active(),c))
        def settings():
            self.popup.destroy()
            self.shell.open_settings()
        put(card,click('System Settings…',settings,'action'))
        self.pop(b,card)
