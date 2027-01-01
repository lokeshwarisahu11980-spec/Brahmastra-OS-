"""Run inside an isolated Aether desktop with python3 tests/files.py."""
import sys
import time
import tempfile
from pathlib import Path
sys.path.insert(0,'/usr/local/share/aether')
from files import Files, HOME, DASH, Gtk, GLib, VIEWS, thumbnail, ART, get, setval

def until(check,timeout=10):
    start=time.monotonic()
    while not check():
        if time.monotonic()-start>timeout:raise TimeoutError(check)
        GLib.MainContext.default().iteration(False)
        time.sleep(.002)

def exercise(base):
    src,dst=base/'source',base/'target'
    src.mkdir()
    dst.mkdir()
    (src/'Alpha.txt').write_text('Aether')
    (src/'Beta.txt').write_text('Hello')
    (src/'.hidden').touch()
    win=Files(src)
    def ready(n):
        until(lambda:win.view is not None and win.view.get_model() is not None and len(win.view.get_model())==n)
    ready(2)
    menu=win.more()
    rows=menu.get_children()
    assert len(rows[0].get_child().get_children())==2
    nested=[row for row in rows if isinstance(row,Gtk.MenuItem) and row.get_submenu()]
    assert len(nested)==2 and [len(row.get_submenu().get_children()) for row in nested]==[5,4]
    menu.destroy()
    win.select_all()
    menu=win.more()
    quick=menu.get_children()[0].get_child().get_children()
    assert len(quick)==3
    quick[1].clicked()
    assert 'Alpha.txt' in win.clip.wait_for_text()
    menu.destroy()
    win.view.unselect_all()
    print('PASS context menu, submenus and copy action',flush=True)
    for mode in VIEWS:
        win.mode(mode)
        ready(2)
        win.select_all()
        assert len(win.selected)==2
        win.toggle_info()
        win.toggle_info()
        print('PASS',mode,flush=True)
    win.toggle_hidden()
    ready(3)
    win.toggle_hidden()
    win.mode('Grid')
    win.search.set_text('alpha')
    until(lambda:len(win.matches)==1)
    win.new_tab(dst)
    until(lambda:win.status.get_text().startswith('0 items'))
    win.close_tab(win.tab)
    ready(1)
    win.search.set_text('')
    ready(2)
    win.pin([src,dst])
    win.pin([dst],src)
    assert win.pins.index(dst)<win.pins.index(src)
    win.unpin(src)
    win.unpin(dst)
    print('PASS hidden files, search, tabs, favorites',flush=True)
    win.select_all()
    win.copy()
    win.go(dst)
    win.paste()
    ready(2)
    assert (dst/'Alpha.txt').read_text()=='Aether'
    move=base/'move'
    move.mkdir()
    win.select_all()
    win.copy(True)
    win.go(move)
    win.paste()
    ready(2)
    assert not list(dst.iterdir())
    win.travel(-1)
    assert win.location==dst
    win.travel(1)
    assert win.location==move
    assert thumbnail(ART/'alpine.png',96).get_width()<=96
    print('PASS copy, cut, paste, history, thumbnail',flush=True)
    large=base/'large'
    large.mkdir()
    for i in range(2000):(large/f'item-{i:04}.txt').touch()
    t=time.monotonic()
    win.go(large)
    ready(2000)
    print('PASS 2000 files',round(time.monotonic()-t,2),'seconds to populate model',flush=True)
    win.mode('Details')
    ready(2000)
    win.resize(540,460)
    until(lambda:win.compact)
    print('PASS compact layout',flush=True)
    win.go(DASH)
    until(lambda:win.status.get_text().startswith('My files'))
    win.hide()

if __name__=='__main__':
    old={k:get(k,v) for k,v in [('/files-hidden',False),('/files-pins','[]'),('/files-view','Grid')]}
    try:
        setval('/files-hidden',False)
        with tempfile.TemporaryDirectory() as folder:exercise(Path(folder))
    finally:
        for key,value in old.items():setval(key,value)
