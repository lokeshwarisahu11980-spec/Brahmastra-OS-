#!/usr/bin/python3
"""Native Aether Settings. Write to the desktop services that own each setting."""
from ui import *
import datetime
import platform
import psutil
import cairo

PAGES={
 'system':('System','Monitor','#377fff','display brightness scale resolution monitor storage files disk space drives memory cpu task manager'),
 'look':('Appearance','Palette','#9358ed','personalization wallpaper background picture theme dark light accent colors colour effects style animation'),
 'windows':('Dock & windows','PanelsTopLeft','#168fc8','multitasking windows switcher snap tiling desktop workspaces bar layout task view'),
 'network':('Wi-Fi & network','Wifi','#2877ef','internet vpn ethernet wireless proxy dns connections airplane nmcli'),
 'devices':('Bluetooth & devices','Bluetooth','#3965d8','printer mouse touchpad keyboard pointers pairing devices shortcuts cursor'),
 'sound':('Sound','Volume2','#e84e72','audio volume microphone speakers input output mute headphones events'),
 'notify':('Notifications','Bell','#ee4a45','alerts do not disturb focus banners popups'),
 'apps':('Apps','LayoutGrid','#ec8a27','applications defaults file associations startup session background installed packages'),
 'power':('Power & battery','BatteryCharging','#1bad69','power sleep suspend energy battery screen timeout saver shutdown'),
 'privacy':('Privacy & security','ShieldCheck','#4275c9','history recent files camera microphone permissions lock password privacy contacts'),
 'access':('Accessibility','Accessibility','#087fe5','text size cursor keyboard contrast sticky keys movement double click'),
 'clock':('Time & language','Globe','#13afaa','region language date time zone clock calendar layout input format'),
 'about':('About & updates','Info','#737c98','device details update release linux version operating system help upgrade system information'),
 'account':('Account','UserRound','#7650cc','profile user login sign in session password lock')
}

if HARDENED:
    PAGES['privacy']=('Security & Privacy','ShieldCheck','#3578f6','firewall secure boot encryption tpm backup antivirus permissions security privacy usb updates')

def rounded(cr,w,h,r):
    for x,y,angle in ((w-r,r,-90),(w-r,h-r,0),(r,h-r,90),(r,r,180)):
        cr.arc(x,y,r,math.radians(angle),math.radians(angle+90))
    cr.close_path()

@lru_cache(20)
def photo(path,limit):
    return GdkPixbuf.Pixbuf.new_from_file_at_scale(str(path),limit,-1,True)

def cover(path,h,hero=False):
    area=Gtk.DrawingArea()
    area.set_size_request(20,h)
    try:pix=photo(path,760 if hero else 132)
    except GLib.Error:pix=photo(ART/'alpine.png',760 if hero else 132)
    def draw(w,cr):
        width,height=w.get_allocated_width(),w.get_allocated_height()
        rounded(cr,width,height,15 if hero else 9)
        cr.clip()
        scale=max(width/pix.get_width(),height/pix.get_height())
        cr.save()
        cr.translate((width-pix.get_width()*scale)/2,(height-pix.get_height()*scale)*(.57 if hero else .5))
        cr.scale(scale,scale)
        Gdk.cairo_set_source_pixbuf(cr,pix,0,0)
        cr.paint();cr.restore()
        if hero:
            grad=cairo.LinearGradient(0,0,width*.85,0)
            grad.add_color_stop_rgba(0,.04,.06,.2,.57)
            grad.add_color_stop_rgba(1,.04,.06,.2,0)
            cr.set_source(grad);cr.paint()
    area.connect('draw',draw)
    return area

class Settings(Gtk.Application):
    def __init__(self):
        super().__init__(application_id='org.aether.Security' if HARDENED and '--security' in sys.argv else 'org.aether.Settings')
        self.window=None
        self.history=[]
        self.forward=[]
        self.page='privacy' if HARDENED and '--security' in sys.argv else 'look'
        self.compact=False
        self.first=None

    def do_activate(self):
        if self.window:
            self.window.deiconify()
            self.window.present()
            return
        self.provider=skin()
        channel('xfwm4').connect('property-changed',lambda c,k,v:skin(self.provider) if k=='/general/show_frame_shadow' else None)
        self.window=win=Gtk.ApplicationWindow(application=self)
        win.set_wmclass('aether-settings','Aether-settings')
        prepare(win,'Settings',954,646)
        win.set_icon(pic(ART/'appSettings.svg',64))
        win.connect('key-press-event',self.key)
        win.connect('size-allocate',self.sizing)
        self.root=box()
        win.add(self.root)
        self.rail=put(self.root,box(True,0,'rail'))
        self.rail.set_size_request(241,-1)
        sidebar_title(self.rail,win,'Settings')
        self.search=put(self.rail,css_class(Gtk.SearchEntry(placeholder_text='Search settings'),'search'))
        self.search.set_margin_start(13);self.search.set_margin_end(13)
        self.search.connect('search-changed',self.find)
        self.search.connect('activate',self.submit)
        self.list=box(True,2,pad=11)
        put(self.rail,scroll(self.list),True)
        body=put(self.root,box(True),True)
        header=put(body,box(False,6,pad=17))
        header.set_margin_start(5);header.set_margin_end(6)
        self.small=put(header,traffic(win))
        self.drawer=put(header,click(glyph('PanelLeft',19),self.show_rail,'round','Show or hide sidebar'))
        self.back=put(header,click(glyph('ChevronLeft',19),lambda:self.travel(False),'round','Go back'))
        self.next=put(header,click(glyph('ChevronRight',19),lambda:self.travel(True),'round','Go forward'))
        self.heading=label('','heading',ell=True)
        self.heading.set_margin_start(7)
        put(header,drag(win,self.heading),True)
        self.content=box(True,13)
        self.content.set_margin_start(25);self.content.set_margin_end(25)
        self.content.set_margin_bottom(22)
        self.body=body
        self.scroll=put(body,scroll(self.content),True)
        self.scroll.set_policy(Gtk.PolicyType.AUTOMATIC,Gtk.PolicyType.AUTOMATIC)
        self.build_nav()
        self.render()
        win.show_all()
        appear(win)
        geo=Gdk.Display.get_default().get_monitor(0).get_geometry()
        w,h=win.get_size()
        win.move(geo.x+(geo.width-w)//2,geo.y+max(40,(geo.height-h)//2-23))
        self.small.set_visible(not self.rail.get_visible())
        win.set_focus(None)

    def sizing(self,win,allocation):
        compact=allocation.width<752
        if compact!=self.compact:
            self.compact=compact
            self.body.show()
            self.rail.set_hexpand(False)
            self.root.set_child_packing(self.rail,False,True,0,Gtk.PackType.START)
            self.rail.set_visible(not compact)
            self.small.set_visible(compact)
    def show_rail(self):
        visible=not self.rail.get_visible()
        self.rail.set_hexpand(bool(self.compact and visible))
        self.rail.get_parent().set_child_packing(self.rail,bool(self.compact and visible),True,0,Gtk.PackType.START)
        self.rail.set_visible(visible)
        self.small.set_visible(not visible)
        self.body.set_visible(not (self.compact and visible))
    def key(self,_,e):
        if e.state&Gdk.ModifierType.CONTROL_MASK and e.keyval==Gdk.KEY_w:
            self.window.close()
            return True
        if e.keyval==Gdk.KEY_Escape:
            if self.search.get_text():self.search.set_text('')
            elif self.compact and self.rail.get_visible():self.show_rail()
            else:self.window.close()
            return True
        if e.state&Gdk.ModifierType.CONTROL_MASK and e.keyval in (Gdk.KEY_f,Gdk.KEY_l):
            if not self.rail.get_visible():self.show_rail()
            self.search.grab_focus()
            return True
        if e.state&Gdk.ModifierType.MOD1_MASK and e.keyval in (Gdk.KEY_Left,Gdk.KEY_Right):
            self.travel(e.keyval==Gdk.KEY_Right)
            return True
        return False
    def build_nav(self):
        for w in self.list.get_children():w.destroy()
        self.nav={}
        profile=box(False,10)
        put(profile,css_class(glyph('UserRound',21,'white'),'avatar'))
        texts=put(profile,box(True,1),True)
        put(texts,label(get('/display-name','Aether'),'bold',ell=True))
        put(texts,label('Live session' if LIVE else 'Local account','sub'))
        put(profile,glyph('ChevronRight',14))
        self.nav['account']=put(self.list,click(profile,lambda:self.goto('account'),'account'))
        for name,(title,symbol,color,terms) in PAGES.items():
            if name=='account':continue
            if name in ('system','network','apps'):
                sep=put(self.list,Gtk.Separator())
                sep.set_margin_top(4);sep.set_margin_bottom(4)
            row=box(False,10)
            put(row,badge(symbol,color))
            put(row,label(title,ell=True),True)
            self.nav[name]=put(self.list,click(row,lambda n=name:self.goto(n),'nav'))
        self.list.show_all()

    def find(self,*_):
        q=self.search.get_text().strip().casefold().replace('-','')
        if not q:self.render();return
        self.first=None
        self.clear('Search results')
        self.card()
        for n,(title,sym,col,terms) in PAGES.items():
            text=(title+' '+terms).casefold().replace('-','')
            if all(word in text for word in q.split()):
                if not self.first:self.first=n
                self.row(title,symbol=sym,action=lambda name=n:self.goto(name))
        if not self.first:
            self.row('No matching settings',info='Try “display”, “apps” or “keyboard”.')
        if self.compact:
            for n,b in self.nav.items():b.set_visible(all(i in (PAGES[n][0]+' '+PAGES[n][3]).casefold().replace('-','') for i in q.split()))
        self.content.show_all()
        if self.window.get_visible():appear(self.content)
    def submit(self,*_):
        if self.search.get_text():
            self.find()
            if self.first:self.goto(self.first)
    def goto(self,n):
        if self.page!=n:
            self.history.append(self.page)
            self.forward=[]
        self.page=n
        self.search.set_text('')
        if self.compact and self.rail.get_visible():self.show_rail()
        self.render()
    def travel(self,forward):
        src,dst=(self.forward,self.history) if forward else (self.history,self.forward)
        if not src:return
        dst.append(self.page)
        self.page=src.pop()
        self.search.set_text('')
        self.render()
    def clear(self,title):
        self.heading.set_text(title)
        for w in self.content.get_children():w.destroy()
        self.scroll.get_vadjustment().set_value(0)
        self.back.set_sensitive(bool(self.history))
        self.next.set_sensitive(bool(self.forward))
    def render(self,keep=False):
        off=self.scroll.get_vadjustment().get_value()
        self.clear(PAGES[self.page][0])
        self.list.show_all()
        for n,b in self.nav.items():css_class(b,'selected',n==self.page)
        getattr(self,'page_'+self.page)()
        self.content.show_all()
        if self.window.get_visible():appear(self.content)
        if keep:GLib.idle_add(self.scroll.get_vadjustment().set_value,off)
    def reskin(self):
        skin(self.provider)
        self.build_nav()
        self.render(True)
    def card(self,title=''):
        if title:
            tag=put(self.content,label(title,'group'))
            tag.set_margin_top(4)
        self.group=put(self.content,box(True,0,'card'))
        return self.group
    def row(self,title,control=None,info=None,symbol=None,action=None):
        if self.group.get_children():
            line=put(self.group,Gtk.Separator())
            line.set_margin_start(16);line.set_margin_end(16)
        row=box(False,13,'row')
        if symbol:put(row,glyph(symbol,18))
        col=put(row,box(True,2),True)
        col.set_valign(Gtk.Align.CENTER)
        put(col,label(title,'medium',ell=True))
        if info:
            t=put(col,label(info,'sub'))
            t.set_line_wrap(True);t.set_max_width_chars(44)
        if isinstance(control,str):control=label(control,'note',ell=True);control.set_max_width_chars(26)
        if control:
            put(row,control);control.set_valign(Gtk.Align.CENTER)
        if action:
            put(row,glyph('ChevronRight',16))
            put(self.group,click(row,action,'jump'))
        else:put(self.group,row)
    def tool(self,title,symbol,cmd,info=None):
        self.row(title,info=info,symbol=symbol,action=lambda:launch(cmd,self.window))
    def switch(self,title,ch,key,default=False,info=None,invert=False,symbol=None):
        w=css_class(Gtk.Switch(),'switch')
        w.set_active(get(key,default,ch)!=invert)
        w.connect('notify::active',lambda sw,_:setval(key,sw.get_active()!=invert,ch))
        self.row(title,w,info,symbol)
    def choose(self,title,items,value,cb,info=None):
        drop=Gtk.ComboBoxText()
        for item,v in items:drop.append_text(item)
        drop.set_active(next((i for i,(_,v) in enumerate(items) if v==value),-1))
        if drop.get_active()<0:
            drop.append_text('Custom');drop.set_active(len(items))
        drop.connect('changed',lambda d:cb(items[d.get_active()][1]) if 0<=d.get_active()<len(items) else None)
        self.row(title,drop,info)
    def segment(self,items,current,cb):
        c=box(False,3,'segment')
        for title,sym,val in items:
            a=box(False,7)
            if sym:put(a,glyph(sym,16))
            put(a,label(title))
            b=put(c,click(a,lambda v=val:cb(v),'seg'))
            css_class(b,'chosen',val==current)
        return c
    def page_look(self):
        wall=current_wall()
        overlay=put(self.content,Gtk.Overlay())
        overlay.add(cover(wall,156,True))
        header=box(False,8,pad=22)
        header.set_valign(Gtk.Align.END)
        titles=put(header,box(True,3),True)
        put(titles,label('Desktop wallpaper','heroText'))
        put(titles,label(next((n for n,f in WALLS if f==wall.name),wall.stem),'heroTitle',ell=True))
        select=box(False,6)
        put(select,glyph('FolderOpen',16,'#192239'))
        put(select,label('Browse'))
        browse=put(header,click(select,self.browse,'glass','Choose a wallpaper'))
        browse.set_valign(Gtk.Align.END)
        overlay.add_overlay(header)
        grid=put(self.content,Gtk.Grid(column_spacing=6,column_homogeneous=True))
        for i,(name,f) in enumerate(WALLS):
            p=ART/f
            thumb=Gtk.Overlay()
            thumb.add(cover(p,59))
            b=click(thumb,lambda path=p:self.set_wall(path),'thumb',name)
            if wall==p:
                css_class(b,'checked')
                check=tint(glyph('Check',13,'white'),'padding:3px;border-radius:50%;background-color:'+accent()+';')
                check.set_halign(Gtk.Align.END);check.set_valign(Gtk.Align.END);check.set_margin_bottom(4);check.set_margin_end(4)
                thumb.add_overlay(check)
            grid.attach(b,i,0,1,1)
        self.card()
        def change(v):
            mode(v);self.reskin()
        self.row('Color mode',self.segment([('Light','Sun',False),('Dark','Moon',True)],dark(),change),symbol='SunMoon')
        choices=box(False,9)
        def select_color(col):
            setval('/accent',col)
            self.reskin()
        for c,n in zip(PALETTE,['Blue','Violet','Orchid','Pink','Red','Orange','Green','Teal']):
            selected=c==accent()
            item=glyph('Check',16,'white') if selected else box()
            b=put(choices,click(item,lambda v=c:select_color(v),'swatch',n))
            tint(b,'background-color:'+c+';'+('box-shadow:0 0 0 2px '+c+';' if selected else ''))
        self.row('Accent color',choices,symbol='Paintbrush')
        self.choose('Performance',performance.PROFILES,get('/performance','auto'),
                    lambda value:setval('/performance',value),
                    'Automatic selects '+dict((v,k) for k,v in performance.PROFILES)[performance.select('auto',*performance.hardware())]+'. Reopen apps to resize caches.')
        self.switch('Window shadows','xfwm4','/general/show_frame_shadow',True,symbol='Layers3')
        self.switch('Interface animations','xsettings','/Gtk/EnableAnimations',True,symbol='Zap')
        self.tool('Fonts & icons','Type','xfce4-appearance-settings')
        self.tool('Advanced desktop settings','Wallpaper','xfdesktop-settings')
    def browse(self):
        dlg=Gtk.FileChooserDialog(title='Choose a wallpaper',transient_for=self.window,action=Gtk.FileChooserAction.OPEN)
        dlg.add_buttons('Cancel',Gtk.ResponseType.CANCEL,'Choose',Gtk.ResponseType.OK)
        images=Gtk.FileFilter();images.set_name('Pictures');images.add_pixbuf_formats();dlg.add_filter(images)
        file=dlg.get_filename() if dlg.run()==Gtk.ResponseType.OK else None
        dlg.destroy()
        if file:self.set_wall(Path(file))
    def set_wall(self,p):
        try:photo(p,760)
        except GLib.Error:
            self.alert('This image could not be opened.');return
        wallpaper(p)
        self.render()
    def alert(self,text):
        dlg=Gtk.MessageDialog(transient_for=self.window,buttons=Gtk.ButtonsType.OK,text=text)
        dlg.run();dlg.destroy()
    def page_windows(self):
        self.card('Multitasking')
        self.tool('Task view','PanelsTopLeft','aether-tasks','Switch, move or arrange open windows')
        self.switch('Snap windows to screen edges','xfwm4','/general/tile_on_move',True,'Drag to an edge, or use Super + Left or Right.')
        self.switch('Align nearby windows','xfwm4','/general/snap_to_windows')
        self.switch('Include all desktops in Alt + Tab','xfwm4','/general/cycle_workspaces')
        self.choose('Virtual desktops',[(str(i),i) for i in range(1,7)],get('/general/workspace_count',3,'xfwm4'),lambda n:setval('/general/workspace_count',n,'xfwm4'))
        self.card('Dock & menu bar')
        self.choose('Dock size',[('Small',34),('Medium',44),('Large',54)],get('/dock-size',44),lambda n:setval('/dock-size',n))
        self.switch('Show running apps in the dock',CFG,'/running',True)
        self.switch('Translucent dock',CFG,'/translucent',True)
        self.card('Menu bar')
        self.switch('Translucent menu bar',CFG,'/glass',True)
        for item in ('Network','Volume','Search'):
            self.switch('Show '+item.lower(),CFG,'/show-'+item,True)
        self.tool('Window behavior','AppWindow','xfwm4-settings')
        self.tool('Workspaces','Layers3','xfwm4-workspace-settings')
        self.tool('Compositor & effects','Sun','xfwm4-tweaks-settings')

    def page_system(self):
        self.card()
        geo=Gdk.Display.get_default().get_monitor(0).get_geometry()
        self.tool('Displays','Monitor','xfce4-display-settings',f'{geo.width} × {geo.height}  ·  Resolution, scale and layout')
        self.row('Sound',symbol='Volume2',action=lambda:self.goto('sound'))
        self.row('Multitasking',symbol='PanelsTopLeft',action=lambda:self.goto('windows'))
        self.card('Storage & memory')
        for title,sym,used,total in self.usage():
            self.row(title,f'{size_text(total-used)} available',symbol=sym)
            p=put(self.group,Gtk.ProgressBar())
            p.set_margin_start(17);p.set_margin_end(17);p.set_margin_bottom(15)
            p.set_fraction(min(1,used/max(1,total)))
        self.tool('Browse files','FolderOpen','aether-files')
        self.tool('Running processes','Gauge','aether-activity')
        self.tool('Advanced system settings','SlidersHorizontal','xfce4-settings-manager')
    def usage(self):
        disk=psutil.disk_usage('/')
        ram=psutil.virtual_memory()
        return [('Temporary storage' if LIVE else 'System disk','HardDrive',disk.used,disk.total),('Memory','Gauge',ram.total-ram.available,ram.total)]
    def page_network(self):
        self.card('Connection status')
        interfaces=psutil.net_if_stats()
        ips=psutil.net_if_addrs()
        wireless=False
        for name,stats in interfaces.items():
            if name=='lo':continue
            wifi=(Path('/sys/class/net')/name/'wireless').exists() or name.startswith('wl')
            wireless|=wifi
            ip=next((a.address for a in ips.get(name,[]) if a.family==2),'')
            self.row(('Wi-Fi' if wifi else 'Ethernet')+' · '+name,ip or ('Connected' if stats.isup else 'Disconnected'),symbol='Wifi' if wifi else 'Network')
        if len(interfaces)<=1:
            self.row('Offline',info='This machine has no network adapter. The browser preview runs without internet access.',symbol='Network')
        if wireless:
            sw=css_class(Gtk.Switch(),'switch')
            sw.set_active(command('nmcli','radio','wifi')=='enabled')
            sw.connect('notify::active',lambda s,_:launch(['nmcli','radio','wifi','on' if s.get_active() else 'off']))
            self.row('Wi-Fi',sw)
            self.tool('Available networks','Wifi',['xfce4-terminal','-x','nmtui','connect'])
        else:self.row('Wi-Fi','No wireless adapter',symbol='Wifi')
        self.card('Network settings')
        self.tool('Connection profiles','SlidersHorizontal','nm-connection-editor','Saved networks, IP addresses, DNS and routes')
        self.tool('Network manager','Network',['xfce4-terminal','-x','nmtui'])
        self.row('Refresh status',symbol='RefreshCw',action=self.render)
    def page_devices(self):
        self.card('Connected devices')
        if list(Path('/sys/class/bluetooth').glob('hci*')):
            self.tool('Pair Bluetooth devices','Bluetooth','blueman-manager')
            self.tool('Bluetooth adapters','SlidersHorizontal','blueman-adapters')
        else:self.row('Bluetooth','No adapter detected',symbol='Bluetooth')
        self.tool('Printers','Printer','system-config-printer','Add and manage print queues')
        self.tool('Removable storage','HardDrive','thunar-volman-settings')
        self.card('Input')
        self.tool('Mouse & touchpad','Mouse','xfce4-mouse-settings','Button order, speed, scrolling and pointer theme')
        self.tool('Keyboard','Keyboard','xfce4-keyboard-settings','Layout, repeat delay and custom shortcuts')
        self.choose('Double-click time',[(str(v)+' ms',v) for v in [250,400,600,850]],get('/Net/DoubleClickTime',400,'xsettings'),lambda v:setval('/Net/DoubleClickTime',v,'xsettings'))
        self.switch('Blink text cursor','xsettings','/Net/CursorBlink',True)
    def page_sound(self):
        self.card('Audio devices')
        if not list(Path('/sys/class/sound').glob('card*')):
            self.row('Audio hardware unavailable',info='No sound card is connected. The browser preview has no audio stream.',symbol='Headphones')
        else:
            import re
            for name,device in [('Output','sink'),('Microphone','source')]:
                default='@DEFAULT_'+device.upper()+'@'
                m=re.search(r'(\d+)%',command('pactl','get-'+device+'-volume',default))
                if not m:continue
                s=Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL,0,100,1)
                s.set_draw_value(False);s.set_value(int(m[1]));s.set_size_request(198,-1)
                s.connect('button-release-event',lambda w,_,d=device,a=default: (launch(['pactl','set-'+d+'-volume',a,str(int(w.get_value()))+'%']) and False))
                s.connect('key-release-event',lambda w,_,d=device,a=default:(launch(['pactl','set-'+d+'-volume',a,str(int(w.get_value()))+'%']) and False))
                self.row(name+' volume',s)
                sw=css_class(Gtk.Switch(),'switch')
                sw.set_active('yes' in command('pactl','get-'+device+'-mute',default))
                sw.connect('notify::active',lambda w,_,d=device,a=default:launch(['pactl','set-'+d+'-mute',a,str(int(w.get_active()))]))
                self.row('Mute '+name.lower(),sw)
        self.tool('Volume mixer','Volume2','pavucontrol','Playback, recording, routing and device profiles')
        self.card('Feedback')
        self.switch('System sounds','xsettings','/Net/EnableEventSounds')
        self.switch('Input feedback','xsettings','/Net/EnableInputFeedbackSounds')
    def page_notify(self):
        ch='xfce4-notifyd'
        self.card()
        self.switch('Do not disturb',ch,'/do-not-disturb',False,'Silence non-critical notification banners.')
        self.switch('Keep notification history',ch,'/notification-log')
        self.switch('Fade out banners',ch,'/do-fadeout',True)
        self.switch('Slide out banners',ch,'/do-slideout')
        self.tool('Apps & notification history','Bell','xfce4-notifyd-config','Banner position, timeouts and per-app preferences')
        self.tool('Send a test notification','MessageSquare',['notify-send','Aether','Notifications are on.'])
    def page_apps(self):
        self.card()
        self.tool('App Store','PackageOpen','aether-store','Download, open and remove applications')
        self.tool('Default applications','AppWindow','xfce4-mime-settings','Browser, email, terminal and file associations')
        self.tool('Startup apps & sessions','Power','xfce4-session-settings')
        self.tool('File manager preferences','FolderOpen','thunar-settings')
        apps=sorted([a for a in Gio.AppInfo.get_all() if a.should_show()],key=lambda a:a.get_name().casefold())
        self.card(f'Installed applications ({len(apps)})')
        for app in apps:
            row=box(False,13,'row')
            put(row,icon(app.get_icon() or 'application-x-executable',24))
            put(row,label(app.get_display_name(),'medium',ell=True),True)
            put(row,glyph('ArrowUpRight'))
            put(self.group,click(row,lambda a=app:launch(a,self.window),'jump'))
    def page_power(self):
        self.card('Energy')
        battery=psutil.sensors_battery()
        self.row('Power source','AC power' if not battery or battery.power_plugged else f'Battery · {battery.percent:.0f}%',symbol='BatteryCharging')
        ch='xfce4-power-manager'
        self.switch('Display power management',ch,'/xfce4-power-manager/dpms-enabled',True)
        key='/xfce4-power-manager/dpms-on-ac-off'
        self.choose('Turn off display on AC',[(f'{i} min' if i else 'Never',i) for i in (0,5,10,15,20,30,45,60)],channel(ch).get_uint(key,15),lambda v:setval(key,v,ch,'uint'))
        self.tool('Power manager','Zap','xfce4-power-manager-settings','Sleep, battery thresholds and button behavior')
        self.card('Session')
        self.tool('Sign out, restart or shut down','Power','aether-power')
    def page_privacy(self):
        if HARDENED:
            import security
            return security.render(self)
        self.card('Activity')
        self.switch('Remember recently opened files','xsettings','/Gtk/RecentFilesEnabled',True)
        self.switch('Save notification history','xfce4-notifyd','/notification-log')
        self.row('Clear recent files list',info='Removes shortcuts only. Your files stay in place.',symbol='Trash2',action=self.clear_recent)
        self.card('Security')
        self.row('Sign-in & password',symbol='KeyRound',action=lambda:self.goto('account'))
        self.row('Camera','Detected' if list(Path('/dev').glob('video*')) else 'No device',symbol='Camera')
        self.tool('Microphone & recording','Mic','pavucontrol','Manage active recording streams in the Recording tab.')
        self.row('Storage encryption','Unavailable in this build',symbol='Shield')
    def clear_recent(self):
        dlg=Gtk.MessageDialog(transient_for=self.window,buttons=Gtk.ButtonsType.OK_CANCEL,text='Clear the recent files list?')
        yes=dlg.run()==Gtk.ResponseType.OK
        dlg.destroy()
        if yes:
            try:Gtk.RecentManager.get_default().purge_items()
            except GLib.Error as e:self.alert(e.message)
            else:self.alert('Recent files list cleared.')
    def page_access(self):
        self.card('Vision')
        self.choose('Desktop text size',[(str(i)+'%',int(i*.96)) for i in (100,125,150,175)],get('/Xft/DPI',96,'xsettings'),lambda v:setval('/Xft/DPI',v,'xsettings'),'Changes font scaling in desktop apps.')
        self.choose('Pointer size',[(str(i)+' px',i) for i in (16,24,32,48,64)],get('/Gtk/CursorThemeSize',24,'xsettings') or 24,lambda v:setval('/Gtk/CursorThemeSize',v,'xsettings'))
        self.switch('Reduce motion','xsettings','/Gtk/EnableAnimations',True,invert=True)
        self.card('Keyboard & pointer')
        self.switch('Sticky keys','accessibility','/StickyKeys',False,'Press shortcut keys one at a time.')
        self.switch('Slow keys','accessibility','/SlowKeys')
        self.switch('Ignore repeated key presses','accessibility','/BounceKeys')
        self.switch('Control pointer with keypad','accessibility','/MouseKeys')
        self.tool('Accessibility options','Accessibility','xfce4-accessibility-settings')
    def page_clock(self):
        self.card('Menu bar clock')
        ch='xfce4-panel';base='/plugins/plugin-10/'
        times=[('24-hour','%a %e %b   %H:%M'),('12-hour','%a %e %b   %I:%M %p'),('Seconds','%a %e %b   %H:%M:%S'),('Time only','%H:%M')]
        self.choose('Time format',times,get(base+'digital-time-format',times[0][1],ch),lambda v:setval(base+'digital-time-format',v,ch))
        zones=['UTC']+[l.split('\t')[2] for l in Path('/usr/share/zoneinfo/zone.tab').read_text().splitlines() if l and not l.startswith('#')]
        picker=Gtk.Entry(placeholder_text='Search city')
        picker.set_width_chars(16)
        model=Gtk.ListStore(str)
        for z in sorted(zones):model.append([z])
        comp=Gtk.EntryCompletion(model=model,text_column=0,minimum_key_length=1)
        comp.set_match_func(lambda c,k,it:k.replace(' ','_') in model[it][0].casefold())
        picker.set_completion(comp)
        picker.set_text(get(base+'timezone','UTC',ch) or 'UTC')
        def apply():
            z=picker.get_text().strip()
            if z in zones:setval(base+'timezone',z,ch)
            else:self.alert('Choose a city from the list or type UTC.')
        controls=box(False,6)
        put(controls,picker);put(controls,click('Apply',apply,'action'))
        self.row('Clock time zone',controls)
        self.card('Language & input')
        self.row('Interface language','English',symbol='Globe')
        self.tool('Keyboard languages','Keyboard','xfce4-keyboard-settings','Choose layouts and a shortcut to switch between them.')
    def page_account(self):
        self.card('Profile')
        controls=box(False,6)
        name=put(controls,Gtk.Entry(text=get('/display-name','Aether'),max_length=22))
        name.set_width_chars(14)
        def apply():
            setval('/display-name',name.get_text().strip() or 'Aether')
            self.build_nav();self.render()
        put(controls,click('Save',apply,'action'))
        self.row('Display name',controls,'Shown in Aether Settings')
        self.row('Username',os.getenv('USER','aether'),symbol='UserRound')
        self.row('Session','Cloud' if CLOUD else 'Live · temporary' if LIVE else 'Local disk',symbol='HardDrive')
        self.card('Sign-in')
        if CLOUD:
            self.row('Browser sign-in',info='Use the browser help menu to sign out. Change the owner password in Railway.',symbol='KeyRound')
        elif LIVE and not HARDENED:
            self.row('Automatic sign-in',info='The live desktop resets at restart. Use the virtual disk edition to set a password and keep files.',symbol='Info')
        else:
            self.tool('Change password','KeyRound',['xfce4-terminal','-x','passwd'])
            self.tool('Lock screen settings','Lock','xfce4-screensaver-preferences')
            self.tool('Lock now','Shield','xflock4')
        self.tool('Session options','Power','aether-power')
    def page_about(self):
        self.card()
        self.row('Aether OS','0.5 · Cloud' if CLOUD else '0.5 · Secure Preview' if HARDENED else '0.4 · Solstice',symbol='Info')
        self.row('Kernel',platform.release(),symbol='Monitor')
        self.row('Processor',f'{platform.machine()} · {os.cpu_count()} logical cores',symbol='Gauge')
        self.row('Memory',size_text(psutil.virtual_memory().total),symbol='HardDrive')
        self.tool('System information','Laptop','xfce4-about')
        self.card('Software updates')
        self.row('Preview channel',info='Updates are deployed from GitHub via Railway.' if CLOUD else 'Upgrade Aether by downloading a new image. Back up your files before replacing a virtual disk.',symbol='RefreshCw')
        self.tool('Installed package versions','PackageOpen',['mousepad','/usr/local/share/aether/installed.tsv'])
        self.tool('Desktop guide','FileText',['mousepad','/usr/local/share/aether/Guide.txt'])

if __name__=='__main__':
    GLib.set_prgname('aether-settings')
    Settings().run()
