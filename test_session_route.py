"""Offline session routing and dependency checks. No system changes."""
import os,runpy,subprocess,tempfile,unittest
from pathlib import Path
here=Path(__file__).resolve().parent
check=runpy.run_path(str(here/'session_graph.py'))['check_graph']
def node(n,**kw):
    return dict(Id=n,Names=n,ActiveState='inactive',LoadState='loaded',Requires='',Wants='',BindsTo='',Upholds='',ConsistsOf='') | kw

class Routing(unittest.TestCase):
    def test_login_output(self):
        launcher=(here/'session-launch.sh').read_text()
        line,=[x for x in launcher.splitlines() if 'session_graph.py' in x]
        for code in (0,1):
            script='set -e\nprobe() { echo notice; echo diagnostic >&2; return %d; }\n'%code
            script+=line.replace('/usr/bin/python','probe')+'\necho started'
            result=subprocess.run(['bash','-c',script],capture_output=True,text=True)
            self.assertEqual(result.returncode,code)
            self.assertEqual(result.stdout,'' if code else 'started\n')
            self.assertEqual(result.stderr,'diagnostic\n')

    def test_validation_output(self):
        launcher=(here/'session-launch.sh').read_text()
        block=launcher[launcher.index('if validation=$('):launcher.index('oldmask=')]
        for message,code,expected in [('config: ok (/cfg)',0,''),('warning',0,'warning\n'),('bad config',1,'bad config\n')]:
            script='set -eu\ncfg=/cfg\nprobe() { echo "$1"; return "$2"; }\n'
            script+=block.replace('/usr/bin/umbriel config validate -c "$cfg"','probe "$1" "$2"')+'echo started'
            result=subprocess.run(['bash','-c',script,'test',message,str(code)],capture_output=True,text=True)
            self.assertEqual(result.returncode,code)
            self.assertEqual(result.stdout,'' if code else 'started\n')
            self.assertEqual(result.stderr,expected)

    def test_previous_launcher(self):
        s=runpy.run_path(str(here/'session.py'))['registered'].__globals__
        s['choose_slot']('Umbra 5','umbra-5')
        launcher=s['artifacts']()[s['L']]
        current=launcher
        launcher=current[:current.index(b'# Check the packaged launcher')]+b'[[ $(/usr/bin/sha256sum /usr/bin/start-umbriel) == 0283fe389e0c7f97* ]] || exit 1\n'+current[current.index(b'exec 9>>'):]
        prior=launcher[:launcher.index(b'if validation=$(')]+b'/usr/bin/umbriel config validate -c "$cfg" || exit 1\n'+launcher[launcher.index(b'oldmask='):]
        old=prior.replace(b'/session_graph.py" >/dev/null',b'/session_graph.py"')
        self.assertNotEqual(old,launcher)
        for actual,ok in ((current,True),(launcher,True),(prior,True),(old,True),(old+b'# changed',False)):
            s['own']=lambda p,b:b==actual
            self.assertEqual(s['registered'](s['L'],current),ok)

    def test_graph(self):
        for rel in ('ConsistsOf','PartOf','After','Before','Requisite','Requires','Wants','BindsTo','Upholds'):
            def unit(n):
                if n=='umbriel.service':
                    return node(n,Wants='umbriel-session.target')
                return node(n,**{'Wants':'umbriel.service',rel:'umbra-orbit.service orbit-wallpaper-engine.service'})
            if rel in ('Requires','Wants','BindsTo','Upholds'):
                with self.assertRaisesRegex(RuntimeError,'startup dependency'):check(unit)
            else:check(unit)

    def test_escapes(self):
        raw=r'app-xapp\x2dsn\x2dwatcher@autostart.service'
        for value in (raw, '"'+raw.replace(chr(92),chr(92)*2)+'"', '"'+raw+'"'):
            seen=[]
            def query(n):
                seen.append(n)
                return node(n,Wants=value+' plain.target' if len(seen)==1 else 'umbriel.service')
            check(query)
            self.assertEqual(seen,['umbriel.service',raw,'plain.target'])

    def test_fail_closed(self):
        for changes in (dict(LoadState='not-found',ActiveState='active'),dict(LoadState='masked'),dict(Id=''),
                        dict(Names=''),dict(Wants='"oops.service'),dict(Wants='invalid'),
                        dict(Names='child.service noctalia.service'),
                        dict(Id='umbra-orbit.service',Names='child.service umbra-orbit.service')):
            with self.assertRaises(RuntimeError):
                check(lambda n:node(n,Wants='child.service') if n=='umbriel.service' else node(n,**changes))
        with self.assertRaises(RuntimeError):check(lambda n: {} )
        with self.assertRaises(RuntimeError):check(lambda n: 1/0)
    def test_optional(self):
        def query(n):
            if n=='umbriel.service':
                return node(n,Wants='session.slice graphical-session.target')
            if n=='session.slice':
                return node(n,Wants='systemd-oomd.service')
            if n=='graphical-session.target':
                return node(n,Wants='arch-update-tray.service')
            return node(n,LoadState='not-found')
        check(query)

    def test_missing(self):
        missing={'LoadState':'not-found'}
        with self.assertRaises(RuntimeError):check(lambda n:node(n,**missing))
        for rel in ('Requires','BindsTo','Upholds'):
            def query(n):
                if n=='umbriel.service':return node(n,Wants='gone.service late.target')
                if n=='late.target':return node(n,**{rel:'gone.service'})
                return node(n,**missing)
            with self.assertRaises(RuntimeError):check(query)
        for changes in (dict(Names='gone.service noctalia.service'),dict(Wants='umbra-orbit.service')):
            with self.assertRaises(RuntimeError):
                check(lambda n:node(n,Wants='gone.service') if n=='umbriel.service' else node(n,**missing,**changes))

    def test_reject_ambiguous_install(self):
        for args in (['install','--plan'], ['--plan','install'], ['']):
            result=subprocess.run(['bash',here/'install.sh',*args],capture_output=True,text=True)
            self.assertEqual(result.returncode,2)
            self.assertNotIn('installation route',result.stdout)

    def test_route(self):
        with tempfile.TemporaryDirectory() as root:
            code=(here/'desktop-route.sh').read_text()
            for s in ('/usr/','/etc/'):code=code.replace(s,root+s)
            code+='\npacman() { echo "$PKG"; }\nsystemctl() { echo "$DM"; }\ndesktop_route\n'
            def route(expected,**env):
                e={'HOME':root,'PATH':'/usr/bin:/bin','DM':'not-found',**env}
                self.assertEqual(subprocess.check_output(['bash','-c',code],text=True,env=e).strip(),expected)
            route('fresh')
            route('alongside',DM='loaded')
            route('alongside',WAYLAND_DISPLAY='wayland-0')
            route('fresh', XDG_SESSION_TYPE='tty', PKG='base\nplasma-framework\ngtk4')
            for key, value in [('DESKTOP_SESSION','custom'), ('XDG_SESSION_TYPE','wayland'),
                               ('XDG_SESSION_TYPE','x11'), ('XDG_SESSION_DESKTOP','gnome')]:
                route('alongside', **{key:value})
            for package in ('plasma-workspace gnome-shell gnome-session xfce4-session cinnamon '
                            'mate-session-manager lxqt-session cosmic-session budgie-desktop lxsession '
                            'pantheon-session deepin-session enlightenment i3-wm openbox sway swayfx '
                            'hyprland hyprland-git niri umbriel noctalia awesome bspwm qtile xmonad '
                            'labwc wayfire river dwm dwl icewm fluxbox herbstluftwm sddm lightdm '
                            'gdm greetd ly plasma-login-manager').split():
                with self.subTest(package=package):
                    route('alongside',PKG='base\n'+package+'\nbash')
            custom=Path(root)/'custom/wayland-sessions/unknown.desktop'
            custom.parent.mkdir(parents=True)
            custom.touch()
            route('alongside', XDG_DATA_DIRS=root+'/other:'+root+'/custom')
            route('fresh')
            for config in ('gnome-shell cinnamon mate-session lxqt lxsession cosmic budgie-desktop '
                           'deepin xfce4 plasmashellrc i3 bspwm awesome qtile openbox labwc river '
                           'wayfire.ini xmonad hypr sway niri').split():
                path=Path(root)/'.config'/config
                path.parent.mkdir(exist_ok=True)
                path.touch()
                route('alongside')
                path.unlink()
                route('fresh')
            for f in ('.local/share/umbra-6-session/manifest.json','usr/share/xsessions/a.desktop','usr/share/wayland-sessions/a.desktop','.config/umbriel/config.toml'):
                path=Path(root)/f
                path.parent.mkdir(parents=True,exist_ok=True)
                path.touch()
                route('alongside')
                path.unlink()
                path.parent.rmdir()
if __name__=='__main__':unittest.main()
