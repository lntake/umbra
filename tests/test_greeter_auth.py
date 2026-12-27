"""Simulate package metadata and sudo. Never call the host greeter."""
from pathlib import Path
import tempfile,subprocess as sp,unittest
root=Path(__file__).resolve().parents[1]
class Auth(unittest.TestCase):
    def exercise(self,mode,expected,argument='--sync'):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d)
            for name in ['noctalia-greeter','noctalia-greeter-apply-appearance']:
                (base/name).touch()
            policy=base/'policy'
            policy.write_text(f"""<policyconfig><action id="org.noctalia.greeter.sync-appearance">
<annotate key="org.freedesktop.policykit.exec.path">{base}/noctalia-greeter-apply-appearance</annotate>
<annotate key="org.freedesktop.policykit.exec.argv1">{argument}</annotate></action></policyconfig>""")
            source=(root/'greeter-auth.sh').read_text().replace('/usr/bin/',d+'/').replace('/usr/share/polkit-1/actions/org.noctalia.greeter.apply-appearance.policy',str(policy)).replace('! -w $f','-f $f')
            script="""set -eu
id(){ echo intake; }
stat(){ echo 0; }
pacman(){ echo noctalia-greeter; }
sudo(){
  case $3 in
    status) case $mode in
        existing) echo "intake: enabled by the noctalia-greeter managed rule" ;;
        unknown) echo 'unknown' ;;
        *) echo "intake: not enabled by the noctalia-greeter managed rule" ;;
    esac ;;
    enable) echo enable; [[ $mode != error ]] ;;
    disable) echo disable ;;
  esac
}
"""+source+"""
mode=$1
if [[ $mode != once ]]; then enable_appearance_sync || echo refused; fi
if [[ $mode != success ]]; then undo_appearance_sync; fi
"""
            result=sp.run(['bash','-c',script,'test',mode],cwd=d,text=True,capture_output=True,check=True)
            self.assertEqual(result.stdout.strip(),expected)
    def test_auto(self): self.exercise('success','enable')
    def test_once(self): self.exercise('once','')
    def test_failure(self): self.exercise('failure','enable\ndisable')
    def test_enable_error(self): self.exercise('error','enable\nrefused\ndisable')
    def test_bad_policy(self): self.exercise('failure','refused','--other')
    def test_unknown(self): self.exercise('unknown','refused')
    def test_existing(self): self.exercise('existing','Preserving existing Noctalia appearance authorization.')
if __name__=='__main__': unittest.main()
