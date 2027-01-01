"""Aether Files. GTK views backed by local files and the Xfce file service."""
from ui import *
import mimetypes
import shutil
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from types import SimpleNamespace

HOME = Path.home()
PLACES = dict(Desktop='Monitor', Documents='FileText', Downloads='Download',
              Pictures='Image', Music='Music', Videos='Film')
COLORS = ['#457aff','#7356ed','#06a19c','#eb6093','#e89125','#8961dc']
VIEWS = dict(Grid='LayoutGrid', List='List', Details='ListTree',
             Columns='Columns3', Gallery='GalleryHorizontalEnd')
ICONS = json.loads((BASE/'files-icons.json').read_text())
POOL = ThreadPoolExecutor(3)
URI = [Gtk.TargetEntry.new('text/uri-list',0,0)]
RECENT = 'Recent'
DASH = 'Home'
TYPES = {'image':'Image','video':'Film','audio':'Music','text':'FileText'}
MIMES = {'application/pdf':'BookOpen','application/zip':'Archive',
         'application/gzip':'Archive','application/x-tar':'Archive',
         'application/json':'CodeXml'}

def clear(container):
    for child in container.get_children():
        child.destroy()

def date(value):
    return datetime.fromtimestamp(value).strftime('%d %b %Y  %H:%M') if value else 'Unavailable'

def kind(path):
    mime = mimetypes.guess_type(path.name)[0] or ''
    if path.suffix.lower() in ('.xlsx','.csv','.ods'): return 'FileSpreadsheet'
    return MIMES.get(mime,TYPES.get(mime.partition('/')[0],'File'))

@lru_cache(384)
def artwork(name, size, color, shape='symbol'):
    stroke = color if shape=='symbol' else 'white'
    symbol = f'<g fill="none" stroke="{stroke}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</g>'
    if shape=='symbol':
        body = f'<g transform="scale(4)">{symbol}</g>'
    else:
        back = '''<defs><linearGradient id="shine" x2="0" y2="1">
          <stop stop-color="white" stop-opacity=".32"/><stop offset="1" stop-color="white" stop-opacity="0"/>
          </linearGradient></defs>'''
        if shape=='folder':
            body = back+f'''<path fill="{color}" d="M5 27Q5 17 15 17H35L45 25H81Q91 25 91 35V72H5Z"/>
            <rect x="11" y="31" width="74" height="40" rx="5" fill="#ffffff" opacity=".88"/>
            <rect x="4" y="36" width="88" height="46" rx="9" fill="{color}"/>
            <rect x="4" y="36" width="88" height="46" rx="9" fill="url(#shine)"/>'''
            if name!='Folder':
                body+=f'<g transform="translate(35 46) scale(1.1)">{symbol}</g>'
        else:
            body=back+f'''<path fill="{color}" d="M17 15Q17 7 25 7H57L79 29V81Q79 89 71 89H25Q17 89 17 81Z"/>
            <path fill="url(#shine)" d="M17 15Q17 7 25 7H57L79 29V81Q79 89 71 89H25Q17 89 17 81Z"/>
            <path fill="white" opacity=".65" d="M57 7V23Q57 29 63 29H79Z"/>
            <g transform="translate(31 36) scale(1.4)">{symbol}</g>'''
    loader=GdkPixbuf.PixbufLoader.new_with_type('svg')
    loader.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 96 96" width="{size}" height="{size}">{body}</svg>'.encode())
    loader.close()
    return loader.get_pixbuf()

def picture(path, folder, size):
    if folder:
        name=PLACES.get(path.name,'Folder')
        color=COLORS[list(PLACES).index(path.name)] if path.name in PLACES else '#4087ef'
        return artwork(name,size,color,'folder')
    name=kind(path)
    color=dict(Image='#e24d92',Film='#7551e2',Music='#ea8050',BookOpen='#e04c53',
               Archive='#d69926',FileSpreadsheet='#169d80',CodeXml='#6e5bce').get(name,'#497ceb')
    return artwork(name,size,color,'file')

def image(pix):
    return Gtk.Image.new_from_pixbuf(pix)

def symbol(name,size=17,color=None):
    icon=image(artwork(name,size,color or ('#dce4ff' if dark() else '#455574')))
    if color is None:icon.file_symbol=(name,size)
    return icon

def recolor(widget):
    if hasattr(widget,'file_symbol'):
        widget.set_from_pixbuf(artwork(*widget.file_symbol,'#dce4ff' if dark() else '#455574'))
    elif isinstance(widget,Gtk.Container):
        for child in widget.get_children():recolor(child)

def tool(parent,name,tip,action):
    return put(parent,click(symbol(name),action,'file-tool',tip))

def thumbnail(path,size):
    try:
        category=kind(path)
        if category=='Image':
            return GdkPixbuf.Pixbuf.new_from_file_at_scale(str(path),size,size,True)
        with tempfile.TemporaryDirectory() as folder:
            target=folder+'/thumb.png'
            if category=='Film':
                cmd=['ffmpegthumbnailer','-i',str(path),'-s',str(size),'-o',target]
            elif category=='BookOpen':
                cmd=['pdftoppm','-singlefile','-scale-to',str(size),'-png',str(path),target[:-4]]
            else:return None
            subprocess.run(cmd,timeout=8,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            return GdkPixbuf.Pixbuf.new_from_file(target)
    except (OSError,GLib.Error,subprocess.SubprocessError):
        return None

def scan(paths,stop):
    rows=[]
    for path in paths:
        if stop.is_set():break
        try:
            info=path.stat()
            folder=path.is_dir()
        except OSError:
            if not path.is_symlink():continue
            info=path.lstat()
            folder=False
        ext=path.suffix[1:].upper()
        rows.append((path,folder,info.st_mtime,info.st_size,'Folder' if folder else ext or 'File'))
    return rows

class Files(Gtk.Window):
    def __init__(self,initial):
        super().__init__()
        prepare(self,'Files',1040,646)
        self.set_icon(pic(ART/'appFolderClosed.svg',64))
        self.provider=skin()
        self.connect('destroy',self.shutdown)
        self.connect('key-press-event',self.key)
        self.connect('size-allocate',self.layout)
        self.tabs=[]
        self.tab=None
        self.compact=None
        self.info=False
        self.hidden=get('/files-hidden',False)
        self.zoom=get('/files-size',64)
        self.sort='Name'
        self.filter='All'
        self.reverse=False
        self.monitor=None
        self.pending=0
        self.generation=0
        self.rows=[]
        self.home_rows=[]
        self.matches=[]
        self.view=self.gallery=None
        self.selected=[]
        self.stop=threading.Event()
        self.recent=Gtk.RecentManager.get_default()
        self.pins=[Path(x) for x in json.loads(get('/files-pins','[]')) if Path(x).is_dir()]
        self.volumes=Gio.VolumeMonitor.get()
        for event in ('mount-added','mount-removed'):
            self.volumes.connect(event,lambda *_:self.navigation())
        self.clip=Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
        self.cut=None
        self.pane=Gtk.Paned.new(Gtk.Orientation.HORIZONTAL)
        self.add(css_class(self.pane,'file-panes'))
        self.rail=box(True,0,'rail')
        self.backdrop()
        self.rail.connect_after('draw',self.draw_wall)
        self.rail.set_size_request(184,-1)
        self.pane.pack1(self.rail,False,False)
        self.pane.set_wide_handle(True)
        self.pane.set_position(216)
        title=sidebar_title(self.rail,self,'Files')
        self.dismiss=tool(title,'PanelLeft','Close sidebar',self.sidebar)
        self.links=box(True,3,pad=12)
        put(self.rail,scroll(self.links),True)
        self.drop_target(self.rail,self.pin)
        self.body=box(True,0,'files-main')
        self.pane.pack2(self.body,True,True)
        head=put(self.body,box(False,4,pad=10))
        self.lights=put(head,traffic(self))
        tool(head,'PanelLeft','Toggle sidebar (F9)',self.sidebar)
        self.tabbar=box(False,4)
        tabs=put(head,scroll(self.tabbar),True)
        tabs.set_policy(Gtk.PolicyType.AUTOMATIC,Gtk.PolicyType.NEVER)
        tabs.set_size_request(72,38)
        tool(head,'Plus','New tab (Ctrl+T)',lambda:self.new_tab(DASH))
        put(head,drag(self,box())).set_size_request(32,-1)
        tool(head,'PanelRight','Information (F4)',self.toggle_info)
        tool(head,'Ellipsis','More options',self.more)
        self.nav=put(self.body,box(False,3))
        self.nav.set_margin_start(12)
        self.nav.set_margin_end(12)
        self.back=tool(self.nav,'ChevronLeft','Back (Alt+Left)',lambda:self.travel(-1))
        self.forward=tool(self.nav,'ChevronRight','Forward (Alt+Right)',lambda:self.travel(1))
        self.up=tool(self.nav,'ArrowUp','Up (Alt+Up)',self.parent_folder)
        tool(self.nav,'RefreshCw','Refresh (F5)',self.reload)
        self.pathbox=put(self.nav,box(False,0,'crumbs'),True)
        self.search=put(self.nav,Gtk.SearchEntry(placeholder_text='Search files'))
        self.search.get_accessible().set_name('Search files')
        self.search.set_width_chars(13)
        self.search.set_max_width_chars(22)
        self.search.connect('search-changed',lambda *_:self.render())
        self.search.connect('activate',self.first_result)
        self.completion=Gtk.EntryCompletion()
        self.completion.set_text_column(0)
        self.completion.set_minimum_key_length(1)
        self.completion.connect('match-selected',lambda c,m,it:self.go(m[it][1]) or True)
        self.search.set_completion(self.completion)
        self.search.connect('stop-search',lambda *_:self.search.set_text('') or self.nav.child_focus(Gtk.DirectionType.TAB_FORWARD))
        self.commands=put(self.body,box(False,3,pad=10))
        self.actions={}
        for icon_name,tip,handler in [
            ('FolderPlus','New folder',lambda:self.create(True)),('Scissors','Cut',lambda:self.copy(True)),
            ('Copy','Copy',self.copy),('Clipboard','Paste',self.paste),('PenLine','Rename',self.rename),
            ('Share2','Share',self.share),('Trash2','Move to Trash',self.trash)]:
            self.actions[tip]=tool(self.commands,icon_name,tip,handler)
        put(self.commands,box(),True)
        tool(self.commands,'ArrowDownUp','Sort and filter',self.sort_menu)
        self.segment=put(self.commands,box(False,0,'segment'))
        self.modes={}
        for mode,ic in VIEWS.items():
            self.modes[mode]=tool(self.segment,ic,mode,lambda m=mode:self.mode(m))
        self.viewmenu=tool(self.commands,'LayoutGrid','View options',self.view_menu)
        middle=put(self.body,box(),True)
        self.content=put(middle,box(True),True)
        self.panel=put(middle,box(True,8,'inspect'))
        self.content.set_margin_start(10)
        self.content.set_margin_end(10)
        self.status=put(self.body,label('','sub file-status',ell=True))
        self.navigation()
        self.show_all()
        self.panel.hide()
        channel(CFG).connect('property-changed',self.preference)
        self.new_tab(initial)
        appear(self)

    def backdrop(self):
        self.tint=None
        if get('/glass',True) and get('/translucent',True):
            try:
                small=GdkPixbuf.Pixbuf.new_from_file_at_scale(str(current_wall()),12,10,False)
                self.tint=small.scale_simple(180,280,GdkPixbuf.InterpType.BILINEAR)
            except GLib.Error:pass
        self.rail.queue_draw()

    def draw_wall(self,widget,cr):
        if self.tint:
            cr.save()
            cr.scale(widget.get_allocated_width()/180,widget.get_allocated_height()/280)
            Gdk.cairo_set_source_pixbuf(cr,self.tint,0,0)
            cr.paint_with_alpha(.16 if dark() else .105)
            cr.restore()
        return False

    def shutdown(self,*_):
        self.stop.set()
        self.generation+=1
        if self.pending:GLib.source_remove(self.pending)
        if self.monitor:self.monitor.cancel()
        if getattr(self,'save_pins',0):self.persist_pins()
        Gtk.main_quit()

    def preference(self,channel,key,value):
        if key in ('/dark','/accent','/translucent','/glass','/background'):
            skin(self.provider)
            recolor(self)
            self.backdrop()
            self.navigation()
            self.render()

    def layout(self,win,allocation):
        compact=allocation.width<790
        if compact!=self.compact:
            self.compact=compact
            self.show_sidebar(not compact)
            if self.tab and self.tab.mode=='Columns':GLib.idle_add(self.render)
        narrow=allocation.width<735
        self.segment.set_visible(not narrow)
        self.viewmenu.set_visible(narrow)
        self.search.set_width_chars(8 if narrow else 16)

    def show_sidebar(self,visible):
        self.dismiss.set_visible(bool(self.compact))
        self.rail.set_visible(visible)
        self.lights.set_visible(not visible)
        self.body.set_visible(not (visible and self.compact))

    def sidebar(self):
        self.show_sidebar(not self.rail.get_visible())

    def pin(self,paths,before=None):
        for path in paths:
            if path==before:continue
            if path in self.pins:self.pins.remove(path)
            if path.is_dir() and path not in [HOME/title for title in PLACES]:
                self.pins.insert(self.pins.index(before) if before in self.pins else len(self.pins),path)
        if getattr(self,'save_pins',0):GLib.source_remove(self.save_pins)
        self.save_pins=GLib.timeout_add(120,self.persist_pins)
        self.navigation()
        if self.location==DASH:self.render()

    def persist_pins(self):
        self.save_pins=0
        setval('/files-pins',json.dumps(list(map(str,self.pins))))
        return False

    def navigation(self):
        clear(self.links)
        self.shortcuts={}
        def link(target,title,ic):
            row=box(False,10)
            put(row,symbol(ic,17,accent()))
            put(row,label(title,ell=True),True)
            button=put(self.links,click(row,lambda:self.go(target),'file-link',title))
            if target in self.pins:
                button.drag_source_set(Gdk.ModifierType.BUTTON1_MASK,URI,Gdk.DragAction.COPY)
                button.connect('drag-data-get',lambda w,c,data,*_:data.set_uris([target.as_uri()]))
                self.drop_target(button,lambda paths:self.pin(paths,target))
                tool(row,'X','Unpin',lambda:self.unpin(target))
            self.shortcuts[target]=button
        link(DASH,'Home','House')
        link(RECENT,'Recents','Clock3')
        put(self.links,label('Favorites','file-caption'))
        for title,ic in PLACES.items():link(HOME/title,title,ic)
        for path in self.pins:link(path,path.name or '/','Pin')
        put(self.links,label('Locations','file-caption'))
        link(HOME,'My files','UserRound' if 'UserRound' in ICONS else 'Folder')
        link(Path('/'),'File system','HardDrive')
        for mount in self.volumes.get_mounts():
            path=mount.get_root().get_path()
            if path:link(Path(path),mount.get_name(),'HardDrive')
        row=box(False,10)
        put(row,symbol('Trash2',17,accent()))
        put(row,label('Trash'))
        put(self.links,click(row,lambda:launch(['thunar','trash:///']),'file-link','Trash'))
        self.links.show_all()
        self.highlight()

    def highlight(self):
        for path,button in self.shortcuts.items():
            css_class(button,'current',bool(self.tab and path==self.location))

    def unpin(self,path):
        self.pins.remove(path)
        self.pin([])

    @property
    def location(self):
        return self.tab.history[self.tab.index]

    def folder(self):
        return self.location if isinstance(self.location,Path) else HOME

    def new_tab(self,target):
        tab=SimpleNamespace(history=[target],index=0,mode=get('/files-view','Grid'),query='')
        self.tabs.append(tab)
        self.switch(tab)

    def switch(self,tab):
        if self.tab:self.tab.query=self.search.get_text()
        self.tab=tab
        self.search.set_text(tab.query)
        self.reload()

    def close_tab(self,tab):
        if len(self.tabs)==1:return self.close()
        index=self.tabs.index(tab)
        self.tabs.remove(tab)
        if tab is self.tab:self.switch(self.tabs[min(index,len(self.tabs)-1)])
        else:self.draw_tabs()

    def draw_tabs(self):
        clear(self.tabbar)
        for tab in self.tabs:
            path=tab.history[tab.index]
            title=path.name or '/' if isinstance(path,Path) else path
            row=put(self.tabbar,box(False,0,'file-tab'))
            css_class(row,'current',tab is self.tab)
            item=put(row,click(label(title,ell=True),lambda t=tab:self.switch(t),'action',str(path)))
            item.set_size_request(98,30)
            item.get_child().set_max_width_chars(18)
            tool(row,'X','Close tab',lambda t=tab:self.close_tab(t))
        self.tabbar.show_all()
        GLib.idle_add(self.reveal_tab)

    def reveal_tab(self):
        if self.tab in self.tabs and self.tabbar.get_parent() and self.tabbar.get_children():
            widget=self.tabbar.get_children()[self.tabs.index(self.tab)]
            adj=self.tabbar.get_ancestor(Gtk.ScrolledWindow).get_hadjustment()
            x=widget.get_allocation().x
            adj.clamp_page(x,x+widget.get_allocated_width())

    def go(self,target):
        if isinstance(target,Path) and not target.is_dir():return self.open(target)
        if self.compact:self.show_sidebar(False)
        if self.location!=target:
            self.tab.history[self.tab.index+1:]=[target]
            self.tab.index+=1
        self.search.set_text('')
        self.reload()

    def travel(self,step):
        index=self.tab.index+step
        if 0<=index<len(self.tab.history):
            self.tab.index=index
            self.search.set_text('')
            self.reload()

    def parent_folder(self):
        if isinstance(self.location,Path):self.go(self.location.parent)

    def crumbs(self):
        clear(self.pathbox)
        if isinstance(self.location,Path):
            path=self.location
            parents=list(reversed(path.parents))+[path]
            if HOME in parents:parents=parents[parents.index(HOME):]
            for part in parents[-(1 if self.compact else 3):]:
                if self.pathbox.get_children():put(self.pathbox,symbol('ChevronRight',12))
                name='My files' if part==HOME else part.name or '/'
                item=label(name,ell=True)
                item.set_max_width_chars(14)
                put(self.pathbox,click(item,lambda p=part:self.go(p),'crumb',str(part)))
        else:put(self.pathbox,label(self.location,'bold',ell=True),True)
        tool(self.pathbox,'Pencil','Edit path (Ctrl+L)',self.edit_path)
        self.pathbox.show_all()

    def edit_path(self):
        clear(self.pathbox)
        entry=put(self.pathbox,Gtk.Entry(),True)
        entry.get_accessible().set_name('Folder path')
        entry.set_width_chars(6)
        entry.set_text(str(self.folder()))
        def enter(widget):
            value=widget.get_text()
            if '://' in value:return launch(['thunar',value],self)
            self.go(Path(os.path.abspath(self.folder()/os.path.expanduser(value))))
        entry.connect('activate',enter)
        entry.connect('key-press-event',lambda w,e:self.crumbs() or True if e.keyval==Gdk.KEY_Escape else False)
        entry.show()
        entry.grab_focus()

    def changed(self,*_):
        if self.pending:GLib.source_remove(self.pending)
        self.pending=GLib.timeout_add(300,self.refresh_changed)

    def refresh_changed(self):
        self.pending=0
        return self.reload()

    def reload(self):
        if self.pending:GLib.source_remove(self.pending)
        self.pending=0
        self.generation+=1
        self.stop.set()
        self.stop=threading.Event()
        self.highlight()
        self.draw_tabs()
        self.crumbs()
        self.back.set_sensitive(self.tab.index>0)
        self.forward.set_sensitive(self.tab.index+1<len(self.tab.history))
        self.up.set_sensitive(isinstance(self.location,Path) and self.location!=Path('/'))
        if self.monitor:self.monitor.cancel()
        self.rows=[]
        self.home_rows=[]
        self.matches=[]
        self.detach_view()
        self.selected=[]
        self.status.set_text('Loading…')
        clear(self.content)
        loading=put(self.content,box(True,10,pad=16),True)
        spinner=put(loading,Gtk.Spinner())
        for _ in range(4):
            row=put(loading,box(False,8,'segment',9))
            put(row,label('  ','file-caption'))
        loading.show_all()
        spinner.start()
        spinner.show()
        if isinstance(self.location,Path):
            try:
                self.monitor=Gio.File.new_for_path(str(self.location)).monitor_directory(Gio.FileMonitorFlags.NONE,None)
                self.monitor.connect('changed',self.changed)
            except GLib.Error:pass
            paths=self.location.iterdir()
        else:
            paths=[Path(i.get_uri_display()) for i in self.recent.get_items() if i.is_local() and i.get_uri_display()][:200]
        stop=self.stop
        def load():
            try:
                home_rows=scan(HOME.iterdir(),stop) if isinstance(paths,list) else []
                GLib.idle_add(loaded,scan(paths,stop),None,home_rows)
            except OSError as error:GLib.idle_add(loaded,[],str(error))
        def loaded(rows,error,home_rows=None):
            if stop.is_set():return
            self.rows=rows
            self.home_rows=home_rows or []
            names=Gtk.ListStore(str,object)
            for path,*_ in (self.home_rows+rows)[:500]:
                if self.hidden or not path.name.startswith('.'):names.append([path.name,path])
            self.completion.set_model(names)
            self.render()
            if error:self.error(error)
        POOL.submit(load)
        return False

    def mode(self,name):
        self.tab.mode=name
        setval('/files-view',name)
        if self.dashboard():self.go(HOME)
        else:self.render()

    def dashboard(self):
        return self.location==DASH and not self.search.get_text().strip()

    def first_result(self,*_):
        self.render()
        if self.matches:self.go(self.matches[0][0])

    def detach_view(self):
        view=self.view
        self.view=self.gallery=None
        if view is not None:view.set_model(None)

    def render(self):
        if not self.tab:return
        self.generation+=1
        self.detach_view()
        self.selected=[]
        clear(self.content)
        query=self.search.get_text().strip().casefold()
        home=self.dashboard()
        for key,w in self.modes.items():css_class(w,'active',key==self.tab.mode and not home)
        rows=self.rows
        if self.location==DASH and query:
            rows=list({r[0]:r for r in self.home_rows+self.rows}.values())
        rows=[r for r in rows if (self.hidden or not r[0].name.startswith('.')) and query in r[0].name.casefold()
              and (home or self.filter=='All' or (r[1] if self.filter=='Folders' else not r[1]))]
        if isinstance(self.location,Path) or query or getattr(self,'sorted_recent',False):
            column={'Name':0,'Modified':2,'Size':3,'Type':4}[self.sort]
            rows.sort(key=lambda r:r[column] if column in (2,3) else str(r[column]).casefold(),reverse=self.reverse)
            rows.sort(key=lambda r:not r[1])
        self.matches=rows
        if home:self.home(rows)
        else:self.browser(rows)
        self.selection([])
        self.content.show_all()
        if not query:appear(self.content,125)

    def home(self,rows):
        page=box(True,12,'file-home',12)
        put(self.content,scroll(page),True)
        put(page,label('Quick Access','heading'))
        flow=put(page,Gtk.FlowBox())
        flow.set_selection_mode(Gtk.SelectionMode.NONE)
        flow.set_homogeneous(True)
        flow.set_min_children_per_line(2)
        flow.set_max_children_per_line(6)
        flow.set_column_spacing(6)
        flow.set_row_spacing(5)
        for title in PLACES:
            path=HOME/title
            tile=box(True,3)
            put(tile,image(picture(path,True,59)))
            put(tile,label(title,'file-name',.5))
            flow.add(click(tile,lambda p=path:self.go(p),'file-tile',title))
        if self.pins:
            put(page,label('Favorites','file-heading'))
            for path in self.pins:self.shortcut(page,path)
        put(page,label('Storage','file-heading'))
        seen=set()
        mounts=[(HOME,'Local storage')]+[(Path(m.get_root().get_path()),m.get_name()) for m in self.volumes.get_mounts() if m.get_root().get_path()]
        for path,title in mounts:
            try:
                disk=shutil.disk_usage(path)
                if path.stat().st_dev in seen or disk.total==0:continue
                seen.add(path.stat().st_dev)
            except OSError:continue
            card=box(True,9,'drive',14)
            row=put(card,box(False,10))
            put(row,symbol('HardDrive',21,accent()))
            put(row,label(title,'bold',ell=True),True)
            put(row,label(f'{size_text(disk.free)} free of {size_text(disk.total)}','sub',ell=True))
            bar=put(card,Gtk.ProgressBar())
            bar.set_fraction(disk.used/disk.total)
            put(page,click(card,lambda p=path:self.go(p),'drive-card',str(path)))
            if path==HOME:
                summary=put(card,box(False,8))
                self.categories(summary)
        line=put(page,box(False,6))
        put(line,label('Recent Files','file-heading'),True)
        put(line,click('View all',lambda:self.go(RECENT),'crumb'))
        for path,*_ in rows[:6]:self.shortcut(page,path)
        if not rows:self.empty(page,'Clock3','No recent files','Files you open will appear here.')

    def categories(self,row):
        stop=self.stop
        gen=self.generation
        pending=put(row,label('Checking personal files…','sub'))
        def update(totals):
            if stop.is_set() or gen!=self.generation:return
            pending.destroy()
            for n,title,color in zip(totals,['Documents','Media','Other'],[0,3,2]):
                dot=label('')
                dot.set_markup(f'<span foreground="{COLORS[color]}">●</span>')
                put(row,dot)
                item=put(row,label(title+'  '+format_size(n),'sub',ell=True),True)
                item.set_tooltip_text(f'{title} in visible personal folders · {format_size(n)}')
            row.show_all()
        def calculate():
            totals=[0,0,0]
            for root,dirs,files in os.walk(HOME):
                if stop.is_set() or gen!=self.generation:return
                dirs[:]=[d for d in dirs if not d.startswith('.') and not os.path.ismount(os.path.join(root,d))]
                for name in files:
                    if stop.is_set() or gen!=self.generation:return
                    if name.startswith('.'):continue
                    p=Path(root)/name
                    try:
                        if p.is_symlink() or not p.is_file():continue
                        k=kind(p)
                        totals[0 if k in ('FileText','FileSpreadsheet','BookOpen') else 1 if k in ('Image','Film','Music') else 2]+=p.stat().st_size
                    except OSError:continue
            GLib.idle_add(update,totals)
        POOL.submit(calculate)

    def shortcut(self,page,path):
        row=box(False,10)
        put(row,image(picture(path,path.is_dir(),32)))
        put(row,label(path.name,ell=True),True)
        put(row,label(str(path.parent),'sub',ell=True))
        put(row,symbol('ChevronRight',14))
        put(page,click(row,lambda:self.go(path),'file-link',str(path)))

    def empty(self,page,ic,title,message):
        group=put(page,box(True,6,'file-empty',12),True)
        group.set_valign(Gtk.Align.CENTER)
        put(group,symbol(ic,32,accent()))
        put(group,label(title,'bold',.5,True))
        put(group,label(message,'sub',.5,True))

    def browser(self,rows):
        mode=self.tab.mode
        area=put(self.content,box(),True)
        if mode=='Columns' and isinstance(self.location,Path):
            for parent in list(self.location.parents)[:1 if self.compact or self.info else 2][::-1]:
                column=box(True,2,pad=6)
                holder=put(area,scroll(column))
                holder.set_size_request(148,-1)
                put(column,label(parent.name or '/','file-caption',ell=True))
                def populate(parent=parent,column=column,gen=self.generation):
                    try:paths=sorted([p for p in parent.iterdir() if not p.name.startswith('.') and p.is_dir()])[:300]
                    except OSError:return
                    def done():
                        if self.generation!=gen:return
                        for path in paths:
                            line=box(False,6)
                            put(line,image(picture(path,True,21)))
                            put(line,label(path.name,ell=True),True)
                            item=put(column,click(line,lambda p=path:self.go(p),'file-link',str(path)))
                            css_class(item,'current',path==self.location or path in self.location.parents)
                        column.show_all()
                    GLib.idle_add(done)
                POOL.submit(populate)
        page=put(area,box(True),True)
        self.drop_target(page,lambda paths:self.transfer(paths,False))
        if not rows:
            event_box=put(page,Gtk.EventBox(),True)
            event_box.set_visible_window(False)
            event_box.connect('button-press-event',lambda w,e:self.more(e) or True if e.button==3 else False)
            page=box(True)
            event_box.add(page)
            if self.search.get_text() or self.filter!='All':self.empty(page,'Search','No matches','Try another name or filter.')
            elif self.location==RECENT:self.empty(page,'Clock3','No recent files','Files you open will appear here.')
            else:self.empty(page,'FolderOpen','This folder is empty','Use Ctrl+Shift+N to create a folder.')
            return
        model=Gtk.ListStore(GdkPixbuf.Pixbuf,str,object,str,str,str)
        grid=mode in ('Grid','Gallery')
        size=self.zoom if grid else self.zoom//2
        if mode=='Gallery':
            self.gallery=put(page,box(True,6,'file-empty',10),True)
        if grid:
            view=Gtk.IconView.new()
            view.set_model(model)
            view.set_pixbuf_column(0)
            view.set_text_column(1)
            view.set_item_width(max(size+18,88))
            view.set_row_spacing(6)
            view.set_column_spacing(6)
            view.set_margin(10)
            view.set_selection_mode(Gtk.SelectionMode.MULTIPLE)
            view.connect('item-activated',lambda w,i:self.go(model[i][2]))
            view.connect('selection-changed',lambda w:self.selection([model[i][2] for i in w.get_selected_items()]) if self.view==w else None)
        else:
            view=Gtk.TreeView(model=model)
            view.set_headers_visible(mode=='Details')
            view.set_search_column(1)
            for title,index,width in [('Name',1,132),('Modified',3,166),('Type',4,80),('Size',5,84)]:
                if index!=1 and mode!='Details':break
                col=Gtk.TreeViewColumn(title)
                col.set_expand(index==1)
                col.set_sizing(Gtk.TreeViewColumnSizing.FIXED)
                col.set_fixed_width(width)
                col.set_resizable(True)
                col.set_clickable(True)
                col.connect('clicked',lambda c,n=title:self.order(n))
                if index==1:
                    iconcell=Gtk.CellRendererPixbuf(xpad=7,ypad=4)
                    col.pack_start(iconcell,False)
                    col.add_attribute(iconcell,'pixbuf',0)
                cell=Gtk.CellRendererText(ellipsize=Pango.EllipsizeMode.END,xpad=6)
                col.pack_start(cell,True)
                col.add_attribute(cell,'text',index)
                view.append_column(col)
            view.set_fixed_height_mode(True)
            view.connect('row-activated',lambda w,i,c:self.go(model[i][2]))
            sel=view.get_selection()
            sel.set_mode(Gtk.SelectionMode.MULTIPLE)
            sel.connect('changed',lambda s:self.selection([model[i][2] for i in s.get_selected_rows()[1]]) if self.view==view else None)
            view.set_rubber_banding(True)
        # Avoid thousands of incremental relayouts during bulk insertion.
        if len(rows)>400:view.set_model(None)
        self.view=view
        css_class(view,'file-view')
        view.connect('button-press-event',self.context)
        view.enable_model_drag_source(Gdk.ModifierType.BUTTON1_MASK,URI,Gdk.DragAction.COPY)
        view.connect('drag-data-get',lambda w,c,data,*_:data.set_uris([p.as_uri() for p in self.selected]))
        self.drop_target(view,lambda paths:self.transfer(paths,False))
        holder=put(page,scroll(view),True)
        holder.set_policy(Gtk.PolicyType.AUTOMATIC,Gtk.PolicyType.AUTOMATIC)
        if mode=='Gallery':holder.set_size_request(-1,140)
        gen=self.generation
        position=0
        requested=set()
        def visible(*_):
            if gen!=self.generation or not view.get_realized() or view.get_model() is None:return False
            bounds=view.get_visible_range()
            if not bounds or not bounds[-1]:return False
            start,end=[i.get_indices()[0] for i in bounds[-2:]]
            for i in range(start,min(position,end+1,start+100)):
                path,d,*_=rows[i]
                if i in requested or d or kind(path) not in ('Image','Film','BookOpen'):continue
                requested.add(i)
                def load(p=path,index=i):
                    if gen!=self.generation:return
                    pix=thumbnail(p,size)
                    def done():
                        if gen==self.generation and pix:model[index][0]=pix
                    GLib.idle_add(done)
                POOL.submit(load)
            return False
        holder.get_vadjustment().connect('value-changed',visible)
        view.connect('size-allocate',visible)
        def fill():
            nonlocal position
            if gen!=self.generation:return False
            for path,d,t,s,k in rows[position:position+180]:
                model.append([picture(path,d,size),path.name,path,date(t),k,'' if d else format_size(s)])
                position+=1
            if position==len(rows):
                if view.get_model() is None:view.set_model(model)
                if mode=='Gallery':view.select_path(Gtk.TreePath.new_first())
                GLib.idle_add(visible)
            return position<len(rows)
        GLib.idle_add(fill)

    def selection(self,paths):
        self.selected=paths
        n=len(paths)
        for name,button in self.actions.items():
            button.set_sensitive(name in ('New folder','Paste') or (n==1 if name=='Rename' else n>0))
        self.status.set_text(('My files  •  '+str(HOME) if self.dashboard() else f'{len(self.matches)} items')+
                             (f'    •    {n} selected' if n else '')+('    •    '+self.filter if not self.dashboard() and self.filter!='All' else ''))
        if self.info:self.inspect()
        if self.gallery:
            clear(self.gallery)
            if n:self.preview(self.gallery,paths[0],max(150,min(360,self.get_allocated_height()-346)))
            self.gallery.show_all()

    def toggle_info(self):
        self.info=not self.info
        if self.compact and self.info and self.get_allocated_width()<510:return self.narrow_info()
        self.panel.set_visible(self.info)
        if self.info:self.inspect()
        else:clear(self.panel)

    def narrow_info(self):
        self.info=False
        self.properties()

    def inspect(self):
        clear(self.panel)
        path=self.selected[0] if self.selected else self.folder()
        page=box(True,7,pad=14)
        holder=put(self.panel,scroll(page),True)
        holder.set_size_request(208,-1)
        self.preview(page,path,136)
        self.metadata(page,path)
        self.panel.show_all()

    def metadata(self,page,path):
        try:
            stat=path.stat()
            info=Gio.File.new_for_path(str(path)).query_info('time::created',Gio.FileQueryInfoFlags.NONE,None)
            for key,value in [('Name',path.name or '/'),('Kind','Folder' if path.is_dir() else mimetypes.guess_type(path.name)[0] or 'File'),
                              ('Size',format_size(stat.st_size) if not path.is_dir() else None),
                              ('Created',date(info.get_attribute_uint64('time::created'))),('Modified',date(stat.st_mtime)),('Location',path.parent)]:
                if value is None:continue
                put(page,label(key,'sub'))
                item=put(page,label(value,ell=True))
                item.set_tooltip_text(str(value))
                item.set_selectable(True)
        except (GLib.Error,OSError) as e:put(page,label(str(e),ell=True))

    def preview(self,page,path,size):
        icon=put(page,image(picture(path,path.is_dir(),min(88,size))),True)
        if not path.is_file():return
        if kind(path) in ('FileText','CodeXml','FileSpreadsheet') and path.suffix not in ('.xlsx','.ods') or path.suffix in ('.md','.log'):
            try:
                with path.open('rb') as stream:content=stream.read(32768).decode('utf-8')
            except (OSError,UnicodeError):return
            icon.destroy()
            text=Gtk.TextView(editable=False,wrap_mode=Gtk.WrapMode.WORD_CHAR)
            text.get_buffer().set_text(content.replace('\0',''))
            put(page,scroll(text,min(size,180)),True)
        elif kind(path) in ('Image','Film','BookOpen'):
            def load():
                pix=thumbnail(path,size)
                def done():
                    if pix and icon.get_parent():icon.set_from_pixbuf(pix)
                GLib.idle_add(done)
            POOL.submit(load)

    def look(self):
        if not self.selected:return
        path=self.selected[0]
        dialog=Gtk.Dialog(title=path.name,transient_for=self,modal=True)
        dialog.set_default_size(min(660,self.get_allocated_width()),min(524,self.get_allocated_height()))
        page=put(dialog.get_content_area(),box(True,10,pad=18),True)
        put(page,label(path.name,'file-heading',.5,True))
        self.preview(page,path,min(364,self.get_allocated_width()-60))
        dialog.add_button('Close',Gtk.ResponseType.CLOSE)
        dialog.add_button('Open',Gtk.ResponseType.OK)
        dialog.connect('key-press-event',lambda w,e:w.response(Gtk.ResponseType.CLOSE) or True if e.keyval==Gdk.KEY_space else False)
        dialog.show_all()
        result=dialog.run()
        dialog.destroy()
        if result==Gtk.ResponseType.OK:self.go(path)

    def error(self,text):
        dlg=Gtk.MessageDialog(transient_for=self,modal=True,message_type=Gtk.MessageType.ERROR,
                              buttons=Gtk.ButtonsType.CLOSE,text='Files')
        dlg.format_secondary_text(str(text))
        dlg.run()
        dlg.destroy()

    def open(self,path):
        try:
            if not path.exists():return self.error(f'{path} could not be found.')
            Gio.AppInfo.launch_default_for_uri(path.as_uri(),None)
            self.recent.add_item(path.as_uri())
        except GLib.Error as e:self.error(e.message)

    def service(self,method,signature,*args):
        interface='org.xfce.Trash' if method=='MoveToTrash' else 'org.xfce.FileManager'
        try:
            bus=Gio.bus_get_sync(Gio.BusType.SESSION,None)
            bus.call_sync('org.xfce.FileManager','/org/xfce/FileManager',interface,method,
                          GLib.Variant(signature,(*args,os.environ['DISPLAY'],'')),None,Gio.DBusCallFlags.NONE,5000,None)
            return True
        except GLib.Error as e:self.error(e.message)

    def create(self,folder):
        if self.location in (DASH,RECENT):self.go(HOME)
        self.name_dialog(self.folder(),folder)

    def rename(self):
        if len(self.selected)==1:
            path=self.selected[0]
            self.name_dialog(path.parent,path.is_dir(),path)

    def name_dialog(self,parent,folder,source=None):
        title='Rename' if source else 'New folder' if folder else 'New document'
        dlg=Gtk.Dialog(title=title,transient_for=self,modal=True)
        page=put(dlg.get_content_area(),box(True,12,pad=18))
        row=put(page,box(False,12))
        put(row,image(picture(source or Path('Untitled.txt'),folder,40)))
        put(row,label(title,'file-heading'))
        entry=put(page,Gtk.Entry(width_chars=30,activates_default=True))
        entry.set_text(source.name if source else 'Untitled' if folder else 'Untitled.txt')
        entry.get_accessible().set_name('Name')
        message=put(page,label(str(parent),'sub',ell=True))
        dlg.add_button('Cancel',Gtk.ResponseType.CANCEL)
        ok=dlg.add_button('Rename' if source else 'Create',Gtk.ResponseType.OK)
        dlg.set_default_response(Gtk.ResponseType.OK)
        def validate(*_):
            name=entry.get_text()
            valid=name not in ('','.','..') and '/' not in name
            if valid and os.path.lexists(parent/name) and parent/name!=source:
                valid=False
                message.set_text('That name is already in use.')
            else:message.set_text(str(parent) if valid else 'Choose a valid file name.')
            ok.set_sensitive(valid)
        entry.connect('changed',validate)
        validate()
        dlg.show_all()
        entry.grab_focus()
        entry.select_region(0,len(entry.get_text()) if folder else len(Path(entry.get_text()).stem))
        while dlg.run()==Gtk.ResponseType.OK:
            name=entry.get_text()
            validate()
            if not ok.get_sensitive():continue
            try:
                if source:
                    if source.name!=name:
                        Gio.File.new_for_path(str(source)).set_display_name(name,None)
                        if source in self.pins:
                            self.pins.remove(source)
                            self.pin([parent/name])
                elif folder:(parent/name).mkdir()
                else:(parent/name).touch(exist_ok=False)
                self.reload()
                break
            except (GLib.Error,OSError) as e:message.set_text(str(e))
        dlg.destroy()

    def trash(self):
        if not self.selected:return
        paths=list(map(str,self.selected))
        dlg=Gtk.MessageDialog(transient_for=self,modal=True,text='Move to Trash?',buttons=Gtk.ButtonsType.CANCEL)
        dlg.format_secondary_text(self.selected[0].name if len(paths)==1 else f'{len(paths)} selected items')
        dlg.add_button('Move to Trash',Gtk.ResponseType.OK)
        result=dlg.run()
        dlg.destroy()
        if result==Gtk.ResponseType.OK:self.service('MoveToTrash','(asss)',paths)

    def properties(self):
        self.service('DisplayFileProperties','(sss)',(self.selected or [self.folder()])[0].as_uri())

    def copy(self,cut=False):
        if self.selected:
            text='\n'.join(p.as_uri() for p in self.selected)
            self.clip.set_text(text,-1)
            self.clip.store()
            self.cut=text if cut else None
            self.status.set_text(f'{len(self.selected)} ready to '+('move' if cut else 'copy'))

    def share(self):
        if not self.selected:return
        paths=list(self.selected)
        dlg=Gtk.Dialog(title='Share',transient_for=self,modal=True)
        page=put(dlg.get_content_area(),box(True,10,pad=18))
        put(page,label('Share locally','file-heading'))
        put(page,label('Local links work on this computer.','sub'))
        dlg.add_button('Cancel',Gtk.ResponseType.CANCEL)
        dlg.add_button('Copy paths',1)
        dlg.add_button('Copy links',2)
        if shutil.which('xdg-email') and all(p.is_file() for p in paths):dlg.add_button('Email',3)
        dlg.show_all()
        result=dlg.run()
        dlg.destroy()
        if result in (1,2):
            self.cut=None
            self.clip.set_text('\n'.join(str(p) if result==1 else p.as_uri() for p in paths),-1)
        if result==3:launch(['xdg-email']+[v for p in paths for v in ('--attach',str(p))],self)

    def paste(self):
        text=self.clip.wait_for_text() or ''
        paths=local_paths(self.clip.wait_for_uris() or text.splitlines())
        if not paths:return self.error('Copy or cut files before pasting.')
        move=text==getattr(self,'cut',None)
        if self.transfer(paths,move):
            self.cut=None
            if self.location in (DASH,RECENT):self.go(HOME)

    def transfer(self,paths,move,target=None):
        return self.service('MoveInto' if move else 'CopyInto','(sassss)',str(self.folder()),list(map(str,paths)),str(target or self.folder()))

    def drop_target(self,w,callback):
        w.drag_dest_set(Gtk.DestDefaults.ALL,URI,Gdk.DragAction.COPY)
        def drop(widget,ctx,x,y,data,*_):
            paths=local_paths(data.get_uris() or [])
            if not paths:return
            if widget is self.view:
                hit=widget.get_path_at_pos(x,y)
                if hit:
                    idx=hit if isinstance(widget,Gtk.IconView) else hit[0]
                    folder=widget.get_model()[idx][2]
                    if folder.is_dir() and folder not in paths:
                        return self.transfer(paths,False,folder)
                if all(p.parent==self.folder() for p in paths):return
            callback(paths)
        w.connect('drag-data-received',drop)

    def popup(self,items,event=None,quick=()):
        def make_menu(entries):
            menu=context_menu()
            for item in entries:
                if not item:
                    menu.append(Gtk.SeparatorMenuItem())
                    continue
                ic,title,cb,*rest=item
                action=Gtk.MenuItem()
                line=box(False,7)
                put(line,symbol(ic,14))
                put(line,label(title),True)
                if rest and rest[0]:
                    shortcut=label(rest[0],'context-shortcut')
                    put(line,shortcut)
                action.add(line)
                if isinstance(cb,list):
                    action.set_submenu(make_menu(cb))
                else:
                    action.connect('activate',lambda _,f=cb:f())
                menu.append(action)
            return menu
        menu=make_menu(items)
        menu.attach_to_widget(self,None)
        if quick:
            row=css_class(Gtk.MenuItem(),'context-toolbar-row')
            bar=box(False,3,'context-quick')
            bar.set_halign(Gtk.Align.CENTER)
            for ic,tip,callback in quick:
                def run(cb=callback):
                    menu.popdown()
                    cb()
                button=click(symbol(ic,14),run,'context-quick-button',tip)
                put(bar,button)
            row.add(bar)
            menu.prepend(Gtk.SeparatorMenuItem())
            menu.prepend(row)
        menu.show_all()
        trigger=event or Gtk.get_current_event()
        if trigger and trigger.type in (Gdk.EventType.BUTTON_PRESS,Gdk.EventType.BUTTON_RELEASE):
            menu.popup_at_pointer(trigger)
        elif self.get_realized():
            menu.popup_at_widget(self,Gdk.Gravity.CENTER,Gdk.Gravity.CENTER,trigger)
        return menu

    def context(self,w,event):
        if event.button!=3:return False
        grid=isinstance(w,Gtk.IconView)
        hit=w.get_path_at_pos(int(event.x),int(event.y))
        sel=w if grid else w.get_selection()
        if hit:
            index=hit if grid else hit[0]
            if w.get_model()[index][2] not in self.selected:
                sel.unselect_all()
                sel.select_path(index)
        else:sel.unselect_all()
        self.more(event)
        return True

    def more(self,event=None):
        items=[]
        quick=[]
        if self.selected:
            p=self.selected[0]
            if len(self.selected)==1:
                items+=[('FolderOpen','Open',lambda:self.go(p)),('Eye','Quick Look',self.look,'Space')]
                if p.is_dir():
                    items.append(('Plus','Open in new tab',lambda:self.new_tab(p)))
                    if p not in [HOME/title for title in PLACES]:
                        items.append(('PinOff','Unpin',lambda:self.unpin(p)) if p in self.pins else ('Pin','Pin to Favorites',lambda:self.pin([p])))
                quick.append(('PenLine','Rename',self.rename))
                items.append(('PenLine','Rename',self.rename,'F2'))
            quick += [('Scissors','Cut',lambda:self.copy(True)),('Copy','Copy',self.copy),('Trash2','Move to Trash',self.trash)]
            items += [None,('Scissors','Cut',lambda:self.copy(True),'Ctrl+X'),('Copy','Copy',self.copy,'Ctrl+C'),
                    ('Share2','Share',self.share),('Trash2','Move to Trash',self.trash,'Delete'),None]
        else:
            quick=[('FolderPlus','New folder',lambda:self.create(True)),('Clipboard','Paste',self.paste)]
            items += [('FolderPlus','New folder',lambda:self.create(True)),('FileText','New document',lambda:self.create(False)),
                      ('Clipboard','Paste',self.paste,'Ctrl+V'),None]
        views=[(ic,name,lambda n=name:self.mode(n)) for name,ic in VIEWS.items()]
        sorts=[('Check' if self.sort==key else 'ArrowDownUp',key,lambda k=key:self.order(k)) for key in ('Name','Modified','Type','Size')]
        items += [('LayoutGrid','View',views),('ArrowDownUp','Sort by',sorts),('RefreshCw','Refresh',self.reload,'F5'),None,
                  ('Eye','Properties',self.properties,'Alt+Enter'),
                  ('Check' if self.hidden else 'Eye','Show hidden files',self.toggle_hidden,'Ctrl+H'),
                  ('Plus','Larger icons',lambda:self.scale(16)),('LayoutGrid','Smaller icons',lambda:self.scale(-16)),
                  ('ExternalLink','Open in Thunar',lambda:launch(['thunar',str(self.folder())]))]
        return self.popup(items,event,quick)

    def toggle_hidden(self):
        self.hidden=not self.hidden
        setval('/files-hidden',self.hidden)
        self.render()

    def scale(self,change):
        self.zoom=max(32,min(128,self.zoom+change))
        setval('/files-size',self.zoom)
        if self.dashboard():self.go(HOME)
        else:self.render()

    def order(self,key):
        self.sorted_recent=True
        self.reverse=not self.reverse if self.sort==key else key in ('Size','Modified')
        self.sort=key
        self.render()

    def sort_menu(self):
        def restrict(value):
            self.filter=value
            if self.dashboard():self.go(HOME)
            else:self.render()
        self.popup([('Check' if self.sort==key else 'ArrowDownUp',key+((' ↓' if self.reverse else ' ↑') if self.sort==key else ''),lambda k=key:self.order(k))
                    for key in ('Name','Modified','Type','Size')]+[None]+
                   [('Check' if self.filter==key else 'SlidersHorizontal',key,lambda k=key:restrict(k)) for key in ('All','Folders','Files')])

    def view_menu(self):
        self.popup([(ic,name,lambda n=name:self.mode(n)) for name,ic in VIEWS.items()])

    def select_all(self):
        if self.view and self.view.get_model() is not None:
            target=self.view if isinstance(self.view,Gtk.IconView) else self.view.get_selection()
            target.select_all()

    def key(self,w,event):
        key=(Gdk.keyval_name(event.keyval) or '').lower()
        ctrl=event.state&Gdk.ModifierType.CONTROL_MASK
        shift=event.state&Gdk.ModifierType.SHIFT_MASK
        if ctrl and key=='l':self.edit_path();return True
        if ctrl and key=='f':self.search.grab_focus();return True
        if isinstance(self.get_focus(),(Gtk.Entry,Gtk.TextView)):return False
        if ctrl:
            actions={'t':lambda:self.new_tab(DASH),'w':lambda:self.close_tab(self.tab),
                     'tab':lambda:self.switch(self.tabs[(self.tabs.index(self.tab)+1)%len(self.tabs)]),
                     'n':lambda:self.create(True) if shift else launch('aether-files'),
                     'a':self.select_all,'x':lambda:self.copy(True),'c':self.copy,'v':self.paste,
                     'h':self.toggle_hidden,'r':self.reload,'plus':lambda:self.scale(16),
                     'equal':lambda:self.scale(16),'minus':lambda:self.scale(-16)}
            actions.update({str(i):lambda m=m:self.mode(m) for i,m in enumerate(VIEWS,1)})
        elif event.state&Gdk.ModifierType.MOD1_MASK:
            actions={'left':lambda:self.travel(-1),'right':lambda:self.travel(1),'up':self.parent_folder,
                     'home':lambda:self.go(HOME),'return':self.properties}
        else:
            actions={'f2':self.rename,'f4':self.toggle_info,'f5':self.reload,'f9':self.sidebar,
                     'backspace':self.parent_folder,'delete':self.trash,'space':self.look,'menu':self.more}
        if key in actions:
            actions[key]()
            return True
        return False

def local_paths(uris):
    return [Path(p) for uri in uris if uri.startswith('file://') for p in [Gio.File.new_for_uri(uri).get_path()] if p]

def format_size(n):
    return GLib.format_size(n)

if __name__=='__main__':
    initial=DASH
    if len(sys.argv)>1:
        arg=sys.argv[1]
        if '://' in arg and not local_paths([arg]):os.execlp('thunar','thunar',arg)
        initial=(local_paths([arg]) or [Path(arg).absolute()])[0]
        if not initial.is_dir():initial=initial.parent
    GLib.set_prgname('aether-files')
    Gdk.set_program_class('Aether-files')
    window=Files(initial)
    Gtk.main()
