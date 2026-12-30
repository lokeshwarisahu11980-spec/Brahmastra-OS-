"""Local-only Settings page. Privileged probes produce a dated, read-only snapshot."""
from ui import *


def read(path):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return ''


def render(page):
    snapshot = dict(line.split('=', 1) for line in read('/run/aether-security/status').splitlines() if '=' in line)
    def terminal(title, icon, args, hint=None, admin=False):
        cmd = ['xfce4-terminal', '--disable-server', '--hold', '-x']
        if admin:
            cmd += ['pkexec']
        page.tool(title, icon, cmd + args, hint)

    def policy(title, icon, op, hint=None):
        terminal(title, icon, ['/usr/local/bin/aether-policy', op], hint, True)

    def preview():
        dlg = Gtk.FileChooserDialog(title='Open isolated preview', transient_for=page.window,
                                    action=Gtk.FileChooserAction.OPEN)
        dlg.add_buttons('Cancel', Gtk.ResponseType.CANCEL, 'Open isolated', Gtk.ResponseType.OK)
        if dlg.run() == Gtk.ResponseType.OK and dlg.get_filename():
            launch(['aether-isolate', dlg.get_filename()], page.window)
        dlg.destroy()

    banner = put(page.content, box(False, 16))
    tint(banner, 'background-image:linear-gradient(to right,#194273,#3456ad);border-radius:18px;padding:16px;')
    put(banner, glyph('ShieldCheck', 39, '#dcecff'))
    messages = put(banner, box(True, 4), True)
    put(messages, tint(label('Security & Privacy', 'bold'), 'color:white;font-size:17px;'))
    put(messages, tint(label('Live system  ·  Temporary' if LIVE else 'Installed system  ·  Local',
                            'sub'), 'color:#dbeaff;'))
    put(banner, click(glyph('RefreshCw', 17), lambda:page.render(True), 'action', 'Reload saved status'))
    page.card('System security overview')
    page.row('Last privileged check', snapshot.get('Checked', 'Unavailable'),
             'Results below are snapshots. Check again after a policy change.', 'Shield')
    policy('Run status checks', 'RefreshCw', 'status', 'Authenticate, then use the refresh button above.')
    page.row('Secure Boot', {'1':'Enabled','0':'Disabled'}.get(snapshot.get('SecureBoot'),'Unknown'),
             symbol='Lock')
    tpm = read('/sys/class/tpm/tpm0/tpm_version_major')
    page.row('Trusted Platform Module', 'TPM '+tpm if tpm else 'Not detected',
             'Firmware measurements · '+snapshot.get('Measured','Log unavailable'), 'Monitor')
    page.row('Disk encryption', snapshot.get('Disk','RAM overlay' if LIVE else 'Unverified'),
             'Live changes disappear on shutdown.' if LIVE else 'EFI boot files remain readable.', 'HardDrive')
    page.row('Address randomization', 'Full' if read('/proc/sys/kernel/randomize_va_space')=='2' else 'Check policy',
             symbol='ShieldCheck')
    page.card('Virus & threat protection')
    defs = [p for p in Path('/var/lib/clamav').glob('*') if p.suffix in ('.cvd','.cld')]
    page.row('ClamAV · on demand', 'Database present' if defs else 'Definitions needed',
             'Scanner profile · '+snapshot.get('Scanner','Unverified')+'. No real-time virus scanning.', 'Shield')
    policy('Update virus definitions','RefreshCw','signatures','Connect to the ClamAV signature service.')
    terminal('Scan Downloads','FolderOpen',['aether-scan'],'Review matches before moving them to quarantine.')
    page.card('Firewall & network protection')
    page.row('Inbound policy',snapshot.get('Firewall','Unknown').title(),
             'All profiles drop unsolicited traffic except essential network control messages and the exceptions below.', 'Network')
    for op, note in [('public','No additional exceptions.'), ('private','Allow rate-limited pings from private IPv4 networks.'),
                     ('trusted','Allow local IPv4 multicast DNS from private networks.')]:
        policy('Apply '+op+' profile','Shield',op,note)
    page.tool('Manage VPN connections','Network','nm-connection-editor')
    policy('Use encrypted DNS','Lock','dns-on','Quad9 over TLS. Can interfere with VPN or local names. '+snapshot.get('DNS','Resolver unverified'))
    policy('Restore network DNS','Wifi','dns-off')
    page.card('Application permissions')
    page.row('Isolated file preview',info='Open a read-only copy in a separate display without network, desktop clipboard, camera or microphone. Other apps share your account.',symbol='Eye',action=preview)
    page.tool('Camera, microphone & location','Camera',['firefox-esr','about:preferences#privacy'],
              'Review site permissions in Firefox. New requests are blocked by default.')
    page.tool('Microphone & active streams','Mic','pavucontrol','Mute inputs and inspect recording applications.')
    page.card('Account & device security')
    page.row('Password and screen lock',info='Open account preferences.',symbol='KeyRound',action=lambda:page.goto('account'))
    terminal('Enroll a security key','KeyRound',['/usr/local/bin/aether-key'],
             'Graphical sign-in and unlock · '+snapshot.get('FIDO','Not confirmed')+'. Replaces any previous key.', True)
    policy('Restrict new USB devices','Lock','usb-lock','Enroll only connected hardware. USBGuard · '+snapshot.get('USB','Not confirmed'))
    policy('Stop USB filtering','Monitor','usb-unlock')
    page.card('Privacy dashboard')
    page.switch('Remember recently opened files','xsettings','/Gtk/RecentFilesEnabled',False)
    page.switch('Save notification history','xfce4-notifyd','/notification-log')
    page.row('Clear recent files list',symbol='Trash2',action=page.clear_recent)
    page.card('Security activity')
    events = read('/var/log/aether-security.log').splitlines()
    if not events:
        page.row('No policy changes recorded',info='Local history for actions completed through the policy tool.',symbol='Info')
    for event in reversed(events[-5:]):
        page.row(event,symbol='Check')
    page.card('Updates & recovery')
    policy('Review signed package updates','RefreshCw','update','Preview changes before applying. Boot components require a new signed image.')
    for op,title in [('save','Create encrypted backup'),('verify','Verify backup data'),('restore','Restore to a separate folder')]:
        terminal(title, 'HardDrive',['aether-backup',op])
    if LIVE:
        terminal('Install to a blank disk','HardDrive',['/usr/local/bin/aether-install'],
                 'UEFI · 8 GB minimum · LUKS2. Requires explicit erase confirmation.', True)
    page.tool('Security & recovery guide','Info',['mousepad','/usr/local/share/aether/Security.txt'])
