"""Aether Home launcher, hosted by the desktop shell."""
from ui import *

FAVORITES=[
 ('Files','appFolderClosed','aether-files'),('Firefox','firefox','firefox-esr'),
 ('Editor','appSquarePen','mousepad'),('Terminal','appTerminal','xfce4-terminal'),
 ('Photos','appImage','ristretto'),('Calculator','appCalculator','aether-calculator'),
 ('App Store','appStore','aether-store'),('Settings','appSettings','aether-settings')]
TOOLS=[
 ('Task Manager','appActivity','aether-activity'),('Displays','video-display','xfce4-display-settings'),('Wallpaper','preferences-desktop-wallpaper','xfdesktop-settings'),
 ('Sound','multimedia-volume-control','pavucontrol'),('Wi-Fi & network','network-wireless','nm-connection-editor'),
 ('Power','battery','xfce4-power-manager-settings'),('Window manager','preferences-system-windows','xfwm4-settings'),
 ('Task view','appPanelsTopLeft','aether-tasks'),('Keyboard','input-keyboard','xfce4-keyboard-settings'),
 ('Mouse & touchpad','input-mouse','xfce4-mouse-settings'),('Notifications','preferences-system-notifications','xfce4-notifyd-config'),
 ('Accessibility','preferences-desktop-accessibility','xfce4-accessibility-settings')]

class Launcher:
    def __init__(self,shell):
        self.shell=shell
        self.win=w=Gtk.ApplicationWindow(application=shell,title='Aether Home')
        prepare(w,'Aether Home',700,560)
        w.set_icon(pic(BASE/'aether.svg',48))
        w.set_skip_taskbar_hint(True)
        w.set_keep_above(True)
        w.connect('delete-event',lambda *_:self.close() or True)
        w.connect('key-press-event',self.key)
        self.root=box(True,17,'launcher',24)
        w.add(self.root)
        self.apps=[]
        self.refresh()
    def refresh(self):
        for widget in self.root.get_children():widget.destroy()
        bar=put(self.root,box(False,12))
        put(bar,traffic(self.win,self.close))
        put(bar,drag(self.win,label('Your space','heading',ell=True)),True)
        put(bar,click(glyph('PanelsTopLeft',20),self.shell.tasks,'round','Task view'))
        put(bar,click(glyph('Settings',20),lambda:self.run('aether-settings'),'round','Settings'))
        put(bar,click(glyph('Power',18),lambda:self.run('aether-power'),'round','Power options'))
        self.search=put(self.root,css_class(Gtk.SearchEntry(),'launcher-search'))
        self.search.set_placeholder_text('Search your apps and settings')
        self.search.connect('search-changed',lambda *_:self.fill())
        self.search.connect('activate',lambda *_:self.submit())
        self.pinned=True
        row=put(self.root,box(False,10))
        self.heading=put(row,label('Your apps','group'),True)
        self.all=put(row,click('All apps',self.switch,'action'))
        self.content=box(True,5)
        self.scroll=put(self.root,scroll(self.content,120),True)
        row=put(self.root,box(False,8))
        for folder in ('Documents','Downloads','Pictures'):
            put(row,click(folder,lambda n=folder:self.run(['aether-files',str(Path.home()/n)]),'action'),True)
        self.fill()
        self.root.show_all()
    def key(self,_,event):
        if event.keyval==Gdk.KEY_Escape:
            if self.search.get_text():self.search.set_text('')
            else:self.close()
            return True
        return False
    def open(self):
        self.apps=[]
        if not self.pinned or self.search.get_text():
            self.pinned=True
            self.search.set_text('')
            self.fill()
        self.scroll.get_vadjustment().set_value(0)
        self.win.show_all()
        g=Gdk.Display.get_default().get_monitor(0).get_geometry()
        w,h=self.win.get_size()
        self.win.move(g.x+(g.width-w)//2,g.y+max(40,g.height-h-105))
        self.win.present()
        appear(self.win)
        self.search.grab_focus()
    def close(self):
        self.win.hide()
    def run(self,cmd):
        self.close()
        if cmd=='aether-settings':self.shell.open_settings()
        elif cmd=='aether-tasks':self.shell.tasks()
        else:launch(cmd)
    def switch(self):
        self.pinned=not self.pinned
        self.search.set_text('')
        self.fill()
    def submit(self):
        self.fill()
        if self.first:self.run(self.first)
    def fill(self):
        q=self.search.get_text().casefold().strip()
        self.first=None
        self.all.get_child().set_text('All apps' if self.pinned else 'Pinned')
        self.heading.set_text('Search results' if q else ('Your apps' if self.pinned else 'All apps'))
        for child in self.content.get_children():child.destroy()
        if not q and self.pinned:
            grid=put(self.content,Gtk.Grid(column_homogeneous=True,row_spacing=8,column_spacing=8))
            for i,(title,sym,cmd) in enumerate(FAVORITES):
                col=box(True,7)
                put(col,icon(sym,56))
                put(col,label(title,align=.5))
                grid.attach(click(col,lambda c=cmd:self.run(c),'tile'),i%4,i//4,1,1)
        else:
            if not self.apps:
                self.apps=sorted([(a.get_display_name(),a.get_icon() or 'application-x-executable',a) for a in Gio.AppInfo.get_all() if a.should_show()],key=lambda a:a[0].casefold())
            seen=set()
            grid=put(self.content,Gtk.Grid(column_homogeneous=True,row_spacing=8,column_spacing=8))
            for title,sym,cmd in (FAVORITES+TOOLS+self.apps if q else self.apps):
                if title in seen or q not in title.casefold():continue
                seen.add(title)
                if not self.first:self.first=cmd
                col=box(True,7)
                put(col,icon(sym,48))
                put(col,label(title,align=.5,ell=True))
                n=len(seen)-1
                grid.attach(click(col,lambda c=cmd:self.run(c),'tile',title),n%4,n//4,1,1)
            if not seen:put(self.content,label('No results','note',.5))
        self.scroll.get_vadjustment().set_value(0)
        self.content.show_all()
        if self.win.get_visible():appear(self.content)
