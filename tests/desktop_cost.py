"""Run on a disposable Xvfb display and private session bus only."""
import os
import sys
import time
import statistics
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace

sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
from shell import Shell
from activity import Activity
from ui import Gdk, GLib, Gtk, setval, get, appear

def drain():
    while Gtk.events_pending():
        Gtk.main_iteration_do(False)
    Gdk.Display.get_default().sync()

def measure(label, callback, count):
    values=[]
    for _ in range(count):
        start=time.perf_counter_ns()
        callback()
        drain()
        values.append((time.perf_counter_ns()-start)/1e6)
    print(label,'n',count,'median ms',round(statistics.median(values),3),
          'p95 ms',round(sorted(values)[int(count*.95)],3),flush=True)

if len(sys.argv)==2:
    desktop=Shell()
    assert desktop.register(None)
    desktop.do_activate()
    drain()
    assert len(desktop.bar.get_children()) >= 10
    # Compare processing one dispatched focus update, excluding timer and user input.
    measure('focus',getattr(desktop,'focus_changed',desktop.draw_dock),100)
    os.execv(sys.executable,[sys.executable,*sys.argv,'activity'])
activity=Activity()
assert activity.register(None)
activity.do_activate()
drain()
assert len(activity.model)>0
activity.switch('Performance')
measure('graph refresh',activity.refresh,40)
if hasattr(Shell,'focus_changed'):
    with patch('psutil.process_iter',side_effect=AssertionError):
        activity.refresh()
    activity.switch('Processes')
    assert len(activity.model)>0
    icon=Gdk.WindowState.ICONIFIED
    for state in (icon,0,icon,0):
        activity.state_changed(activity.window,SimpleNamespace(changed_mask=icon,new_window_state=state))
        assert bool(activity.source)==(state==0)
    for mode in ('quality','balanced','light'):
        assert setval('/performance',mode)
        drain()
        assert get('/performance','auto')==mode
        appear(activity.window)
    assert activity.window.get_opacity()==1
activity.window.destroy()
drain()
assert not activity.source
print('desktop checks passed')
