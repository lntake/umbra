"""Run explicitly with python tests/installer_matrix.py. Only the menu and review run."""
from pathlib import Path
import itertools,subprocess,tempfile,concurrent.futures,os
root=Path(__file__).resolve().parents[1]
s=(root/'install.sh').read_text()
assert "if [[ -n $browser_package" in s and s.index("if [[ -n $browser_package") < s.index("stage='package installation'")
menu="""set -eu
source ./keyring.sh
keyring_available(){ [[ $K != 0 ]]; }
systemctl(){ echo graphical.target; }
pacman(){ [[ $B == 1 ]]; }
greeter_user=test
request=$HOME/request
die(){ echo "$*" >&2; exit 2; }
"""+s[s.index('choose() {'):s.index("if [[ -n $browser_package")].replace('source ./community.sh',':').replace('    choose_widgets','    :').replace('if helium_entry >/dev/null','if [[ $B == 2 ]]')+"""
echo "@$profile $preset $layout $browser $helium_sync $orbit $power $ocr $greeter_theme $install_keyring"
"""
def cases():
 for p,k,l,b,g,r in itertools.product(range(1,4),(1,2),(1,2),range(3),(1,2),range(3)):
    for br in range(1,5 if b else 4):
     for sync,w,o in itertools.product((1,2) if br==4 else [0],(1,2,3) if p!=1 else [0],(1,2) if k==2 else [0]):
        yield b,r,[p,k,l,br,sync,w,o,g,r]
def run(case):
 b,r,a=case
 p,k,l,br,sync,w,o,g,r=a
 ans=''.join(str(x)+'\n' for x in a if x)
 res=subprocess.run(['bash','-c',menu],cwd=root,input=ans+'y\n',text=True,capture_output=True,env=dict(HOME=home,PATH='/usr/bin:/bin',B=str(b),K=str(r)),timeout=6)
 yn=lambda x:'yes' if x else 'no'
 expected='@'+' '.join(['','minimal','recommended','personal'][p:p+1]+[['','standard','personal'][k],['','us','se'][l],['','firefox','chromium','none','helium'][br],'Enable' if sync==1 else 'Skip',yn(w in (1,2)),yn(w==1),yn(o==1),'auto' if g==1 else 'once',yn(r==1)])
 assert res.returncode==0 and res.stdout.strip().endswith(expected),(case,res.stderr[-300:],res.stdout[-180:],expected)
with tempfile.TemporaryDirectory() as home:
 with concurrent.futures.ThreadPoolExecutor(6) as pool:print('Fresh PASS',len(list(pool.map(run,cases()))))
