"""Aether Files uses Thunar for transfers and advanced file operations."""
import shutil
from datetime import datetime
from ui import *

HOME = Path.home()
PLACES = ('Desktop', 'Documents', 'Downloads', 'Pictures', 'Music', 'Videos')


def clear(widget):
    for child in widget.get_children():
        child.destroy()


def browse(path):
    launch(['thunar', str(path)])


class Files(Gtk.Window):
    def __init__(self, target):
        super().__init__()
        prepare(self, 'Files', 1024, 660)
        self.theme = skin()
        self.set_icon(pic(ART / 'appFolderClosed.svg', 64))
        self.connect('destroy', lambda *_: Gtk.main_quit())
        self.connect('key-press-event', self.key)
        self.pane = Gtk.Paned.new(Gtk.Orientation.HORIZONTAL)
        self.add(self.pane)
        side = box(True, 5, 'rail')
        self.pane.pack1(side, False, False)
        self.pane.set_position(208)
        self.side = side
        self.links = box(True, 5, pad=12)
        put(side, scroll(self.links), True)
        self.pins = [Path(p) for p in json.loads(get('/files-pins', '[]')) if Path(p).is_dir()]
        body = box(True, 10, pad=12)
        self.pane.pack2(body, True, False)
        title = put(body, box(False, 8))
        put(title, traffic(self))
        self.button(title, 'view-sidebar-symbolic', 'Sidebar', self.toggle)
        put(title, drag(self, label('Files', 'app-title')), True)
        self.button(title, 'list-add-symbolic', 'New tab', lambda: self.new(None))
        self.button(title, 'window-close-symbolic', 'Close tab', self.close_tab)
        self.tabs = put(body, Gtk.Notebook(), True)
        self.tabs.set_scrollable(True)
        self.tabs.connect('switch-page', lambda *args: GLib.idle_add(self.sidebar))
        self.new(target)
        self.sidebar()
        self.show_all()
        channel(CFG).connect('property-changed', self.changed)
        appear(self)

    def changed(self, channel, key, value):
        if key in ('/accent', '/dark'):
            skin(self.theme)

    def page(self):
        return self.tabs.get_nth_page(self.tabs.get_current_page())

    def toggle(self):
        self.side.set_visible(not self.side.get_visible())

    def close_tab(self):
        if self.tabs.get_n_pages() == 1:
            self.close()
        else:
            self.tabs.remove_page(self.tabs.get_current_page())

    def button(self, parent, name, tip, callback):
        return put(parent, click(icon(name, 17), callback, 'action', tip))

    def sidebar(self):
        clear(self.links)
        def link(path, name, symbol):
            row = box(False, 9)
            put(row, icon(symbol, 18))
            put(row, label(name, ell=True), True)
            button = put(self.links, click(row, lambda: self.go(path), 'nav', name))
            css_class(button, 'selected', self.page().path == path)
        link(None, 'Home', 'user-home-symbolic')
        link('Recent', 'Recents', 'document-open-recent-symbolic')
        put(self.links, label('Favorites', 'note'))
        for name in PLACES:
            link(HOME/name, name, 'folder-' + name.lower() + '-symbolic')
        for path in self.pins:
            link(path, path.name, 'starred-symbolic')
        put(self.links, label('Locations', 'note'))
        link(HOME, 'My files', 'folder-symbolic')
        link(Path('/'), 'File system', 'drive-harddisk-symbolic')
        put(self.links, click('Trash', lambda: browse('trash:///'), 'nav'))
        self.links.show_all()
        return False

    def pin(self):
        path = self.page().path
        if not isinstance(path, Path):
            return
        if path in self.pins:
            self.pins.remove(path)
        elif path not in [HOME/name for name in PLACES]:
            self.pins.append(path)
        setval('/files-pins', json.dumps([str(p) for p in self.pins]))
        self.sidebar()

    def new(self, path):
        page = box(True, 8, pad=10)
        page.path = path
        page.history = [path]
        page.position = 0
        page.monitor = None
        page.generation = 0
        nav = put(page, box(False, 4))
        page.back = self.button(nav, 'go-previous-symbolic', 'Back', lambda: self.travel(-1))
        page.forward = self.button(nav, 'go-next-symbolic', 'Forward', lambda: self.travel(1))
        self.button(nav, 'go-up-symbolic', 'Parent', lambda: self.go(page.path.parent if isinstance(page.path, Path) else HOME))
        self.button(nav, 'view-refresh-symbolic', 'Refresh', self.load)
        page.address = put(nav, Gtk.Entry(width_chars=8), True)
        page.address.connect('activate', lambda w: self.go(Path(w.get_text()).expanduser().absolute()))
        page.search = put(nav, Gtk.SearchEntry(width_chars=10, placeholder_text='Search'))
        page.search.connect('search-changed', lambda *_: self.render(page))
        strip = put(page, box(False, 5))
        self.button(strip, 'starred-symbolic', 'Pin or unpin folder', self.pin)
        put(strip, click('Manage in Thunar', lambda: browse(page.path if isinstance(page.path, Path) else HOME), 'action'))
        put(strip, box(), True)
        page.mode = put(strip, Gtk.ComboBoxText())
        for name in ('Grid', 'List', 'Details', 'Columns', 'Gallery'):
            page.mode.append_text(name)
        page.mode.set_active(0)
        page.mode.connect('changed', lambda *_: self.render(page))
        page.content = put(page, box(True), True)
        page.status = put(page, label('', 'note', ell=True))
        page.show_all()
        self.tabs.append_page(page, label('Home'))
        self.tabs.set_current_page(-1)
        self.load()

    def travel(self, step):
        page = self.page()
        if 0 <= page.position + step < len(page.history):
            page.position += step
            page.path = page.history[page.position]
            self.load()

    def go(self, path):
        if isinstance(path, Path) and not path.is_dir():
            try:
                Gio.AppInfo.launch_default_for_uri(path.as_uri(), None)
                Gtk.RecentManager.get_default().add_item(path.as_uri())
            except GLib.Error as exc:
                self.page().status.set_text(exc.message)
            return
        page = self.page()
        page.history[page.position+1:] = [path]
        page.position += 1
        page.path = path
        self.load()

    def load(self):
        page = self.page()
        path = page.path
        page.search.set_text('')
        page.back.set_sensitive(page.position > 0)
        page.forward.set_sensitive(page.position + 1 < len(page.history))
        page.address.set_text(str(path or HOME))
        self.tabs.set_tab_label_text(page, (path.name or '/') if isinstance(path, Path) else path or 'Home')
        self.sidebar()
        self.render(page)

    def render(self, page):
        page.generation += 1
        generation = page.generation
        clear(page.content)
        page.status.set_text('')
        query = page.search.get_text().casefold()
        path = page.path
        if path is None and not query:
            panel = box(True, 14, pad=14)
            put(page.content, scroll(panel), True)
            put(panel, label('Quick Access', 'heading'))
            grid = put(panel, Gtk.Grid(column_spacing=10, row_spacing=10, column_homogeneous=True))
            for i, name in enumerate(PLACES):
                tile = box(True, 5, pad=10)
                put(tile, icon('folder-' + name.lower(), 48))
                put(tile, label(name, align=.5, ell=True))
                grid.attach(click(tile, lambda p=HOME/name: self.go(p), 'card'), i%3, i//3, 1, 1)
            disk = shutil.disk_usage(HOME)
            put(panel, label('Local storage', 'app-title'))
            put(panel, Gtk.ProgressBar(fraction=disk.used / disk.total))
            put(panel, label(f'{size_text(disk.free)} free of {size_text(disk.total)}', 'note'))
            put(panel, click('Recent files', lambda: self.go('Recent'), 'action'))
            panel.show_all()
            page.content.show_all()
            return
        mode = page.mode.get_active_text()
        area = put(page.content, box(False, 8), True)
        if mode == 'Columns' and isinstance(path, Path):
            parents = box(True, 4)
            put(area, scroll(parents)).set_size_request(140, -1)
            for parent in reversed(path.parents):
                put(parents, click(label(parent.name or '/', ell=True), lambda p=parent: self.go(p), 'nav'))
        model = Gtk.ListStore(GdkPixbuf.Pixbuf, str, object, str, str)
        if mode in ('Grid', 'Gallery'):
            view = Gtk.IconView.new_with_model(model)
            view.set_pixbuf_column(0)
            view.set_text_column(1)
            view.set_item_width(106)
            view.set_selection_mode(Gtk.SelectionMode.MULTIPLE)
            view.connect('item-activated', lambda w, i: self.go(model[i][2]))
        else:
            view = Gtk.TreeView(model=model)
            view.get_selection().set_mode(Gtk.SelectionMode.MULTIPLE)
            view.append_column(Gtk.TreeViewColumn('', Gtk.CellRendererPixbuf(), pixbuf=0))
            for title, column in [('Name', 1), ('Modified', 3), ('Size', 4)]:
                if column > 1 and mode != 'Details':
                    break
                cell = Gtk.CellRendererText(ellipsize=Pango.EllipsizeMode.END, ypad=9)
                field = Gtk.TreeViewColumn(title, cell, text=column)
                field.set_expand(column == 1)
                field.set_sort_column_id(column)
                view.append_column(field)
            view.connect('row-activated', lambda w, i, c: self.go(model[i][2]))
        holder = put(area, scroll(view), True)
        holder.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        if mode == 'Gallery':
            preview = put(area, Gtk.Image())
            def show_image(widget):
                selection = widget.get_selected_items()
                preview.clear()
                if selection:
                    file = model[selection[0]][2]
                    if file.suffix.lower() in ('.png', '.jpg', '.jpeg', '.webp', '.gif'):
                        try:
                            preview.set_from_pixbuf(pic(file, 230))
                        except GLib.Error:
                            pass
            view.connect('selection-changed', show_image)
        page.content.show_all()
        if path == 'Recent':
            paths = (Path(item.get_uri_display()) for item in Gtk.RecentManager.get_default().get_items()
                     if item.is_local() and item.get_uri_display())
        else:
            paths = (path or HOME).iterdir()
        theme = Gtk.IconTheme.get_default()
        icons = {}
        size = 56 if mode in ('Grid', 'Gallery') else 24
        def populate():
            if page.generation != generation or not page.get_parent():
                return False
            for _ in range(100):
                try:
                    file = next(paths)
                except StopIteration:
                    page.status.set_text(f'{len(model)} items')
                    return False
                except OSError as exc:
                    page.status.set_text(str(exc))
                    return False
                if file.name.startswith('.') or query not in file.name.casefold():
                    continue
                try:
                    stat = file.stat()
                except OSError:
                    continue
                folder = file.is_dir()
                name = 'folder' if folder else Gio.content_type_get_generic_icon_name(Gio.content_type_guess(file.name, None)[0])
                if name not in icons:
                    try:
                        icons[name] = theme.load_icon(name, size, Gtk.IconLookupFlags.FORCE_SIZE)
                    except GLib.Error:
                        icons[name] = None
                model.append([icons[name], file.name, file, datetime.fromtimestamp(stat.st_mtime).strftime('%Y-%m-%d  %H:%M'),
                              '' if folder else GLib.format_size(stat.st_size)])
            return True
        GLib.idle_add(populate)

    def key(self, window, event):
        key = (Gdk.keyval_name(event.keyval) or '').lower()
        if event.state & Gdk.ModifierType.CONTROL_MASK:
            action = {'t':lambda: self.new(None), 'w':self.close_tab, 'l':self.page().address.grab_focus,
                      'f':self.page().search.grab_focus, 'r':self.load}.get(key)
            if action:
                action()
                return True
        if key == 'f5':
            self.load()
            return True
        return False


if __name__ == '__main__':
    GLib.set_prgname('aether-files')
    Gdk.set_program_class('Aether-files')
    window = Files(Path(sys.argv[1]).absolute() if len(sys.argv)>1 else None)
    Gtk.main()
