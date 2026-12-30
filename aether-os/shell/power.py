#!/usr/bin/python3
"""Aether session actions."""
from ui import *
import socket
import threading


def dispatch(action, cloud):
    if cloud:
        # Ask the authenticated viewer to confirm the action.
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
            client.settimeout(4)
            client.connect('/run/aether-power.sock')
            client.sendall((action+'\n').encode())
            if client.recv(16) != b'OK':
                raise OSError('Open the desktop in an active browser tab and retry.')
        return
    if action == 'switch':
        commands = [['xfce4-screensaver-command', '--lock'], ['dm-tool', 'switch-to-greeter']]
    elif action == 'logout':
        commands = [['xfce4-session-logout', '--logout']]
    else:
        commands = [['loginctl', {'halt':'poweroff', 'reboot':'reboot'}[action]]]
    for command in commands:
        subprocess.run(command, check=True, timeout=20)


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
            ('Switch user','UserRound','Return to sign-in','switch'),
            ('Sign out','UserRound','End your session','logout'),
            ('Restart','RefreshCw','Start Aether again','reboot'),
            ('Shut down','Power','Stop the desktop' if CLOUD else 'Turn off this computer','halt')]):
            content=box(True,8,'power-action-content')
            put(content,badge(symbol,['#6f62e9','#3483ed','#c16cd7','#e85970'][i]))
            put(content,label(title,'group',.5))
            put(content,label(description,'sub',.5))
            button=click(content,lambda a=action,t=title:self.action(a,t),'power-action',title)

            grid.attach(button,i%2,i//2,1,1)
        bottom=put(root,box(False,0))
        put(bottom,label('Save your work before signing out.','sub'),True)
        if not CLOUD and (HARDENED or not LIVE):
            put(bottom,click('Lock',lambda:launch(['xflock4'],w),'action'))
        put(bottom,click('Cancel',w.close,'action'))
        w.show_all()
        appear(w)

    def key(self,widget,event):
        if event.keyval==Gdk.KEY_Escape:
            self.window.close()
            return True
        return False

    def action(self,action,title):
        if not CLOUD and action != 'switch':
            dialog=Gtk.MessageDialog(transient_for=self.window,modal=True,
                message_type=Gtk.MessageType.QUESTION,text=title+'?')
            dialog.format_secondary_text('Open applications will close. Save your work first.')
            dialog.add_buttons('Cancel',Gtk.ResponseType.CANCEL,title,Gtk.ResponseType.OK)
            answer=dialog.run()
            dialog.destroy()
            if answer != Gtk.ResponseType.OK:
                return
        self.window.set_sensitive(False)

        def perform():
            try:
                dispatch(action, CLOUD)
            except (OSError, subprocess.SubprocessError) as exc:
                GLib.idle_add(self.failed, title, str(exc))
            else:
                GLib.idle_add(self.window.close)

        threading.Thread(target=perform,daemon=True).start()

    def failed(self, title, reason):
        self.window.set_sensitive(True)
        dialog=Gtk.MessageDialog(transient_for=self.window,modal=True,
            message_type=Gtk.MessageType.ERROR,buttons=Gtk.ButtonsType.CLOSE,
            text=title+' could not finish')
        dialog.format_secondary_text(reason+'\nTry again or return to your desktop.')
        dialog.run()
        dialog.destroy()

if __name__=='__main__':
    GLib.set_prgname('aether-power')
    Power().run()
