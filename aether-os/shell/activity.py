#!/usr/bin/python3
"""Aether's process and performance monitor."""
from ui import *
import psutil

class Activity(Gtk.Application):
    def __init__(self):
        super().__init__(application_id='org.aether.Activity')
        self.window=None
        self.page='Processes'
        self.processes={}
        self.history=[]
        self.source=0

    def do_activate(self):
        if self.window:
            self.window.present()
            return
        self.provider=skin()
        channel(CFG).connect('property-changed',lambda *_:skin(self.provider))
        self.window=w=Gtk.ApplicationWindow(application=self)
        w.set_wmclass('aether-activity','Aether-activity')
        prepare(w,'Task Manager',970,640)
        w.set_icon(pic(ART/'appActivity.svg',64))
        w.connect('destroy',self.closed)
        root=box()
        w.add(root)
        rail=put(root,box(True,4,'rail'))
        rail.set_size_request(241,-1)
        sidebar_title(rail,w,'Task Manager')
        nav=put(rail,box(True,5,pad=11),True)
        self.nav={}
        for name,symbol in [('Processes','LayoutGrid'),('Performance','Gauge')]:
            line=box(False,10)
            put(line,badge(symbol,PALETTE[len(self.nav)]))
            put(line,label(name))
            self.nav[name]=put(nav,click(line,lambda n=name:self.switch(n),'nav'))
        main=put(root,box(True,12,pad=22),True)
        header=put(main,box(False,8))
        self.panes=SplitView(w,rail,main,header,'Processes')
        self.title=self.panes.title
        self.end=put(header,click('End task',self.terminate,'action'))
        self.search=put(main,css_class(Gtk.SearchEntry(placeholder_text='Search processes'),'search'))
        self.search.connect('search-changed',lambda *_:self.refresh(False))
        w.connect('key-press-event',self.keys)
        self.summary=put(main,box(False,10))
        self.cpu=put(self.summary,label('CPU  —','stat'),True)
        self.memory=put(self.summary,label('Memory  —','stat'),True)
        self.count=put(self.summary,label('Processes  —','stat'),True)
        self.stack=put(main,Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE,transition_duration=115),True)
        self.model=Gtk.ListStore(int,str,str,str)
        self.tree=Gtk.TreeView(model=self.model)
        self.tree.set_headers_visible(True)
        self.tree.get_selection().connect('changed',lambda sel:self.end.set_sensitive(sel.count_selected_rows()>0))
        for index,name in enumerate(('PID','Name','CPU','Memory')):
            cell=Gtk.CellRendererText()
            column=Gtk.TreeViewColumn(name,cell,text=index)
            column.set_resizable(True)
            column.set_expand(index==1)
            column.set_sort_column_id(index)
            self.tree.append_column(column)
            if index>=2:
                def numeric(model,a,b,index):
                    def value(row):return float(model[row][index].split()[0].rstrip('%'))
                    return (value(a)>value(b))-(value(a)<value(b))
                self.model.set_sort_func(index,numeric,index)
        self.stack.add_named(scroll(self.tree),'Processes')
        self.chart=Gtk.DrawingArea()
        self.chart.set_size_request(230,100)
        self.chart.connect('draw',self.draw_chart)
        panel=box(True,10,'card',14)
        put(panel,label('Processor activity','group'))
        put(panel,label('CPU utilization over the last minute','note'))
        put(panel,self.chart,True)
        self.details=put(panel,label('','note'))
        self.details.set_line_wrap(True)
        self.stack.add_named(scroll(panel),'Performance')
        self.switch('Processes')
        psutil.cpu_percent(None)
        w.show_all()
        self.refresh()
        w.connect('window-state-event',self.state_changed)
        self.resume()
        appear(w)

    def resume(self):
        if not self.source:
            self.source=GLib.timeout_add_seconds(4 if profile()=='light' else 2,self.refresh)

    def state_changed(self,w,event):
        if event.changed_mask & Gdk.WindowState.ICONIFIED:
            if event.new_window_state & Gdk.WindowState.ICONIFIED:
                if self.source:GLib.source_remove(self.source)
                self.source=0
            elif self.window:
                self.refresh()
                self.resume()
        return False

    def keys(self,win,event):
        if event.state&Gdk.ModifierType.CONTROL_MASK and event.keyval==Gdk.KEY_f:
            self.switch('Processes')
        return self.panes.shortcuts(win,event,self.search)

    def switch(self,name):
        self.panes.detail()
        previous=self.page
        self.page=name
        self.title.set_text(name)
        self.stack.set_visible_child_name(name)
        self.end.set_visible(name=='Processes')
        self.end.set_sensitive(self.tree.get_selection().count_selected_rows()>0)
        self.search.set_visible(name=='Processes')
        for n,b in self.nav.items():css_class(b,'selected',n==name)

        if previous!=name:self.refresh(False)

    def refresh(self,sample=True):
        if not self.window:return False
        cpu=psutil.cpu_percent(None) if sample or not self.history else self.history[-1]
        memory=psutil.virtual_memory()
        if sample:self.history=(self.history+[cpu])[-30:]
        self.cpu.set_text('CPU  %.0f%%'%cpu)
        self.memory.set_text('Memory  %.0f%%'%memory.percent)
        self.details.set_text('%.0f%% CPU  ·  %.1f / %.1f GB memory  ·  %s logical cores'%(cpu,memory.used/2**30,memory.total/2**30,psutil.cpu_count()))
        if self.page=='Performance':
            self.count.set_text('Processes  %s'%len(psutil.pids()))
            self.chart.queue_draw()
            return True
        procs=list(psutil.process_iter(['pid','name','memory_info','create_time']))
        self.count.set_text('Processes  %s'%len(procs))
        selected=self.tree.get_selection().get_selected()
        selected_pid=selected[0][selected[1]][0] if selected[1] else None
        query=self.search.get_text().casefold()
        rows=[]
        for proc in procs:
            try:
                info=proc.info
                name=info['name'] or '(unknown)'
                if query and query not in (name+' '+str(info['pid'])).casefold():continue
                usage=proc.cpu_percent(None)
                rss=info['memory_info'].rss if info['memory_info'] else 0
                rows.append((info['pid'],name,usage,rss,info['create_time']))
            except (psutil.NoSuchProcess,psutil.AccessDenied,psutil.ZombieProcess):continue
        rows.sort(key=lambda row:(-row[2],-row[3],row[1].casefold()))
        self.model.clear()
        self.processes={}
        for pid,name,usage,rss,created in rows:
            iterator=self.model.append([pid,name,'%.1f%%'%usage,'%.1f MB'%(rss/1048576)])
            self.processes[pid]=(name,created)
            if pid==selected_pid:self.tree.get_selection().select_iter(iterator)
        return True

    def draw_chart(self,area,cr):
        a=area.get_allocation()
        w,h=a.width,a.height
        cr.set_source_rgba(.28,.42,.72,.15)
        for i in range(5):
            y=h*i/4
            cr.move_to(0,y);cr.line_to(w,y)
        cr.stroke()
        if len(self.history)>1:
            cr.set_source_rgb(.21,.48,.96)
            cr.set_line_width(3)
            for i,v in enumerate(self.history):
                x=w*(i+30-len(self.history))/29
                y=h*(1-v/100)
                if i:cr.line_to(x,y)
                else:cr.move_to(x,y)
            cr.stroke()
        return False

    def terminate(self):
        model,iterator=self.tree.get_selection().get_selected()
        if not iterator:return
        pid=model[iterator][0]
        name,created=self.processes.get(pid,('',None))
        dialog=Gtk.MessageDialog(transient_for=self.window,modal=True,message_type=Gtk.MessageType.QUESTION,text='End '+name+'?')
        dialog.format_secondary_text('Unsaved work in this process may be lost.')
        dialog.add_buttons('Cancel',Gtk.ResponseType.CANCEL,'End task',Gtk.ResponseType.OK)
        result=dialog.run()
        dialog.destroy()
        if result!=Gtk.ResponseType.OK:return
        try:
            proc=psutil.Process(pid)
            if proc.create_time()!=created:raise psutil.NoSuchProcess(pid)
            proc.terminate()
        except (psutil.Error,OSError) as exc:
            error=Gtk.MessageDialog(transient_for=self.window,modal=True,message_type=Gtk.MessageType.ERROR,buttons=Gtk.ButtonsType.CLOSE,text='Could not end task')
            error.format_secondary_text(str(exc))
            error.run()
            error.destroy()
        self.refresh()

    def closed(self,*_):
        if self.source:GLib.source_remove(self.source)
        self.source=0
        self.window=None

if __name__=='__main__':
    GLib.set_prgname('aether-activity')
    Activity().run()
