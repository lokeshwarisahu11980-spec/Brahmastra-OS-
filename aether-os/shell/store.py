"""Aether App Store. GTK displays launchers registered by real Alpine packages."""
from ui import *
import threading

APPS=[line.split('|') for line in (BASE/'catalog').read_text().splitlines()]
CATEGORIES=['Discover','Installed','Office','Creative','Media','Developer','Utilities','Games']
ICONS=['LayoutGrid','PackageOpen','FileText','Palette','Volume2','Layers3','Settings','Zap']
DIRECTORY=Path('/usr/share/applications')

class Store(Gtk.Application):
    window=None
    busy=False
    current='Discover'
    def __init__(self):
        super().__init__(application_id='org.aether.Store')

    def do_activate(self):
        if self.window:
            self.window.deiconify()
            self.window.present()
            return
        self.provider=skin()
        channel(CFG).connect('property-changed',lambda *_:skin(self.provider))
        self.window=w=Gtk.ApplicationWindow(application=self)
        w.set_wmclass('aether-store','Aether-store')
        prepare(w,'App Store',954,646)
        w.set_icon(pic(ART/'appStore.svg',64))
        w.connect('delete-event',self.closing)
        root=box()
        w.add(root)
        rail=put(root,box(True,5,'rail'))
        rail.set_size_request(241,-1)
        sidebar_title(rail,w,'App Store')
        self.search=put(rail,css_class(Gtk.SearchEntry(placeholder_text='Search apps'),'search'))
        self.search.set_margin_start(12)
        self.search.set_margin_end(12)
        self.search.connect('search-changed',lambda *_:self.render())
        self.search.connect('stop-search',lambda *_:self.panes.detail())
        nav=box(True,5,pad=11)
        put(rail,scroll(nav),True)
        self.buttons={}
        for i,section in enumerate(CATEGORIES):
            if i==2:put(nav,label('  Categories','sub')).set_margin_top(16)
            line=box(False,10)
            put(line,badge(ICONS[i],PALETTE[i]))
            put(line,label(section))
            self.buttons[section]=put(nav,click(line,lambda s=section:self.go(s),'nav'))
        foot=put(rail,box(True,5,pad=16))
        put(foot,label('Alpine Linux 3.22','bold'))
        put(foot,label('Signed packages','sub'))
        main=put(root,box(True,12,pad=22),True)
        self.panes=SplitView(w,rail,main,put(main,box(False,8)),'Discover')
        self.heading=self.panes.title
        w.connect('key-press-event',self.panes.shortcuts,self.search)
        self.search.connect('activate',lambda *_:self.panes.detail())
        self.search.set_tooltip_text('Find apps (Ctrl+F). Press Enter to see results.')
        self.list=box(True,9)
        self.scroll=put(main,scroll(self.list),True)
        status=put(main,box(False,9))
        self.spinner=put(status,Gtk.Spinner())
        self.notice=put(status,label('','note',ell=True),True)
        self.default='Cloud · Installed apps may reset on redeploy' if CLOUD else 'Live session   ·   Installed apps are cleared on restart' if LIVE else 'Applications are installed for this computer'
        self.notice.set_text(self.default)
        self.render()
        w.show_all()
        appear(w)
        if rail.get_visible():self.search.grab_focus()

    def closing(self,*_):
        if self.busy:self.window.iconify()
        return self.busy

    def go(self,category):
        self.panes.detail()
        self.current=category
        self.search.set_text('')
        self.render()

    def render(self,keep=False):
        q=self.search.get_text().casefold().strip()
        category=self.current
        self.heading.set_text('Search results' if q else category)
        for name,b in self.buttons.items():css_class(b,'selected',not q and category==name)
        for child in self.list.get_children():child.destroy()
        if category=='Discover' and not q:
            hero=put(self.list,box(False,10,'storehero'))
            col=put(hero,box(True,5),True)
            put(col,label('AETHER  /  ESSENTIALS','kicker'))
            put(col,label('Make it yours','heading',ell=True))
            put(col,label('23 free apps for work, play and creativity.','note',ell=True))
            for name,size in [('inkscape',51),('libreoffice-writer',63),('vlc',54)]:put(hero,icon(name,size))
        count=0
        for pkg,title,group,desktop,description in APPS:
            path=DIRECTORY/(desktop+'.desktop')
            installed=path.is_file()
            if q:
                if q not in ' '.join((title,group,pkg,description)).casefold():continue
            elif category=='Installed':
                if not installed:continue
            elif category not in ('Discover',group):continue
            count+=1
            row=put(self.list,box(False,14,'card row'))
            sym={'vlc-qt':'vlc','drawing':desktop}.get(pkg,pkg)
            put(row,icon(sym,46))
            copy=put(row,box(True,4),True)
            copy.set_valign(Gtk.Align.CENTER)
            put(copy,label(title,'group',ell=True))
            put(copy,label(description,'note',ell=True))
            if installed:
                rm=put(row,click('Remove',lambda p=pkg,t=title:self.change('del',p,t),'action'))
                rm.set_valign(Gtk.Align.CENTER)
                rm.set_sensitive(not self.busy)
                action=click('Open',lambda f=path:self.open_app(f),'action getapp')
            else:
                action=click('Install',lambda p=pkg,t=title:self.change('add',p,t),'action getapp')
                action.set_sensitive(not self.busy)
            put(row,action).set_valign(Gtk.Align.CENTER)
        if not count:
            put(self.list,label('No matching applications' if q else 'Apps installed from the store will appear here.','note',.5))
        self.list.show_all()
        if not keep:
            self.scroll.get_vadjustment().set_value(0)
            appear(self.list)

    def open_app(self,path):
        info=Gio.DesktopAppInfo.new_from_filename(str(path))
        if info:launch(info,self.window)
        else:self.notice.set_text('Launcher unavailable. Reopen the store to refresh.')

    def change(self,op,pkg,title):
        if self.busy:return
        if op=='del':
            dialog=Gtk.MessageDialog(transient_for=self.window,modal=True,message_type=Gtk.MessageType.QUESTION,text='Remove '+title+'?')
            dialog.format_secondary_text('Save your work and close the app first. This also removes unused dependencies.')
            dialog.add_buttons('Cancel',Gtk.ResponseType.CANCEL,'Remove',Gtk.ResponseType.OK)
            answer=dialog.run()
            dialog.destroy()
            if answer!=Gtk.ResponseType.OK:return
        self.busy=True
        self.render(True)
        self.spinner.start()
        self.notice.set_text(('Downloading and installing ' if op=='add' else 'Removing ')+title+'…')
        def worker():
            try:
                cmd=['doas','-n'] if LIVE and not HARDENED else ['pkexec']
                if LIVE and Path('/run/aether-native').exists():
                    # The disposable filesystem belongs to this unprivileged user.
                    cmd=[]
                proc=subprocess.Popen(cmd+['/usr/local/bin/aether-package',op,pkg],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,errors='replace')
                lines=[]
                for line in proc.stdout:
                    lines.append(line.strip())
                    if line.startswith('('):GLib.idle_add(self.notice.set_text,title+'   ·   '+line.strip())
                result=proc.wait()
                error='\n'.join(lines[-12:]) if result else ''
                if result and not error:error='Installation was canceled or permission was denied.'
            except OSError as exc:error=str(exc)
            GLib.idle_add(self.finished,op,title,error)
        threading.Thread(target=worker,daemon=True).start()

    def finished(self,op,title,error):
        self.busy=False
        self.spinner.stop()
        self.render(True)
        self.notice.set_text(title+('   ·   Operation failed' if error else ' installed' if op=='add' else ' removed'))
        if error:
            dialog=Gtk.MessageDialog(transient_for=self.window,modal=True,message_type=Gtk.MessageType.ERROR,buttons=Gtk.ButtonsType.CLOSE,text='Could not finish the request')
            dialog.format_secondary_text(error[-650:])
            dialog.run()
            dialog.destroy()
        return False

if __name__=='__main__':
    GLib.set_prgname('aether-store')
    Store().run()
