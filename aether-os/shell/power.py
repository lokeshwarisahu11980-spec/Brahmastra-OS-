#!/usr/bin/python3
"""Aether session actions."""
from ui import *

class Power(Gtk.Application):
    def __init__(self):
        super().__init__(application_id='org.aether.Power')
        self.window=None

    def do_activate(self):
        if self.window:
            self.window.present()
            return
        self.provider=skin()
        channel(CFG).connect('property-changed',lambda *_:skin(self.provider))
        self.window=w=Gtk.ApplicationWindow(application=self)
        w.set_wmclass('aether-power','Aether-power')
        prepare(w,'Power options',550,410)
        w.set_icon(pic(BASE/'aether.svg',48))
        w.connect('key-press-event',self.key)
        root=box(True,17,'power-window',26)
        w.add(root)
        top=put(root,box(False,8))
        put(top,traffic(w))
        put(top,drag(w,label('Aether','app-title')),True)
        put(top,icon('aether',36))
        title=put(root,box(True,6))
        put(title,label('Ready to step away?','heading'))
        put(title,label('Choose what you would like to do.','note'))
        grid=put(root,Gtk.Grid(column_homogeneous=True,column_spacing=10,row_spacing=10),True)
        for i,(title,symbol,description,action) in enumerate([
            ('Lock','Lock','Unavailable in live session' if LIVE and not HARDENED else 'Secure your session','lock'),
            ('Sign out','UserRound','End your session','logout'),
            ('Restart','RefreshCw','Start Aether again','reboot'),
            ('Shut down','Power','Turn off this computer','halt')]):
            content=box(True,8,'power-action-content')
            put(content,badge(symbol,['#6f62e9','#3483ed','#c16cd7','#e85970'][i]))
            put(content,label(title,'group',.5))
            put(content,label(description,'sub',.5))
            button=click(content,lambda a=action,t=title:self.action(a,t),'power-action',title)
            if action=='lock' and LIVE and not HARDENED:button.set_sensitive(False)
            grid.attach(button,i%2,i//2,1,1)
        bottom=put(root,box(False,0))
        put(bottom,label('Save your work before signing out.','sub'),True)
        put(bottom,click('Cancel',w.close,'action'))
        w.show_all()
        appear(w)

    def key(self,widget,event):
        if event.keyval==Gdk.KEY_Escape:
            self.window.close()
            return True
        return False

    def action(self,action,title):
        if action=='lock':
            launch(['xflock4'],self.window)
            self.window.close()
            return
        dialog=Gtk.MessageDialog(transient_for=self.window,modal=True,message_type=Gtk.MessageType.QUESTION,text=title+'?')
        dialog.format_secondary_text('Make sure you have saved your work.')
        dialog.add_buttons('Cancel',Gtk.ResponseType.CANCEL,title,Gtk.ResponseType.OK)
        answer=dialog.run()
        dialog.destroy()
        if answer==Gtk.ResponseType.OK:
            if launch(['xfce4-session-logout','--'+action,'--fast'],self.window):
                self.window.close()

if __name__=='__main__':
    GLib.set_prgname('aether-power')
    Power().run()
