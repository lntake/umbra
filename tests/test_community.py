import subprocess,itertools,runpy,tomllib,unittest
from pathlib import Path
root=Path(__file__).resolve().parents[1]
g=runpy.run_path(str(root/'guided.py'))

class Community(unittest.TestCase):
    def test_plugin_choices(self):
        # Exercise the installer's actual menu without running its setup steps.
        installer = (root/'install.sh').read_text()
        start = installer.index('choose() {')
        menu = installer[start:installer.index('\n}', start)+2]
        script = menu + """
        set -eu
        source ./community.sh
        packages=()
        orbit=no
        choose_widgets
        echo "Packages: ${packages[*]}"
        """
        for answer, selected, packages in [
            ('1', 'settings,keys,cat,todo,notes,send',
             'python-tomlkit libnotify rust zenity wl-clipboard gcc make pkgconf'),
            ('2', 'none', ''),
            ('', 'settings,keys', 'python-tomlkit libnotify'),
        ]:
            with self.subTest(answer=answer):
                result = subprocess.run(['bash','-c',script], cwd=root, check=True,
                                        input=(answer+'\n')*6, text=True, capture_output=True)
                self.assertEqual(result.stderr.count('  1  Enable (default)\n  2  Skip\n'), 2)
                self.assertEqual(result.stderr.count('  1  Enable\n  2  Skip (default)\n'), 4)
                self.assertEqual(result.stdout.splitlines()[-2:],
                                 ['Community selection: '+selected, 'Packages: '+packages])

    def test_no_ssh_provisioning(self):
        for name in ('install.sh','community.sh','docs/arch-packages.txt','session.py'):
            self.assertNotRegex((root/name).read_text().lower(), r'openssh|sshd|ssh.launcher')
        self.assertNotIn('ssh',g['PLUGINS'])

    def test_combinations(self):
        for bits in itertools.product([False,True],repeat=len(g["PLUGINS"])):
            names=[k for k,on in zip(g['PLUGINS'],bits) if on]
            d=tomllib.loads(g['bar'](names))
            for option in ('peek','album_art_only','hide_artist'):
                self.assertIs(d['widget']['media'][option],False)
            for option in ('hide_when_idle','hide_when_no_media'):
                self.assertIs(d['widget']['media'][option],True)
            self.assertIs(d['widget']['audio_visualizer']['show_when_idle'],True)
            b=d['bar']['default']
            ids=sum([b[k] for k in ('start','center','end')],[])
            self.assertEqual(len(ids),len(set(ids)))
            self.assertEqual(d['widget']['umbra_date']['format'],'{:%a %d %b}')
            prefix = ['umbra_cat', 'spacer'] if 'cat' in names else []
            self.assertEqual(b['center'], prefix + ['umbra_date', 'umbra_time_gap', 'clock'])
            self.assertEqual(d['widget']['umbra_time_gap'], dict(type='spacer', anchor=True))
            self.assertEqual([k for k in ids if d['widget'].get(k, {}).get('anchor')], ['umbra_time_gap'])
            for key,entry in g['WIDGETS'].items():
                name='umbra_'+key
                self.assertEqual(name in ids,key in names)
                self.assertEqual(name in d['widget'],key in names)
                if key in names:self.assertEqual(d['widget'][name]['type'],entry)
            self.assertNotIn('umbra_ssh',ids)
            if 'keys' in names:
                self.assertTrue(d['plugin_settings']['soul/umbriel-keybinds']['scan_includes'])
            if 'todo' in names:
                self.assertFalse(d['widget']['umbra_todo']['show_label'])
            order=['notes','todo','send','keys']
            self.assertEqual(b['start'],['workspaces','clipboard']+['umbra_'+k for k in order if k in names])
            self.assertEqual(b['end'][:4],['media','audio_visualizer','umbra_media_gap','tray'])
            if 'send' in names:
                self.assertEqual(d['plugin_settings']['0rgl/localsend-plus'],dict(visibility='hidden',auto_accept='off'))
    def test_invalid(self):
        for bad in ['ssh','cat,cat','', 'cat,other','none,cat','../cat']:
            self.assertRaises(SystemExit,g['widget_names'],bad)
    def test_none(self):
        self.assertEqual(g['widget_names']('none'),[])

if __name__=='__main__': unittest.main()
