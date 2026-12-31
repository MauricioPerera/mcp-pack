import argparse, hashlib, json, os, platform, struct, shutil, subprocess, tarfile, tempfile, zipfile
from pathlib import Path
args=argparse.ArgumentParser(description="Verify the exact standalone installer artifact without network")
args.add_argument("input",type=Path)
args.add_argument("--arch",choices=("amd64","arm64"),required=True)
opts=args.parse_args()
P=opts.input.resolve(strict=True)
arch={"x86_64":"amd64","aarch64":"arm64"}.get(platform.machine())
assert arch==opts.arch, ("wrong native runner",platform.machine(),opts.arch)
machine={"amd64":62,"arm64":183}[arch]
def elf_machine(path):
    with path.open("rb") as f: data=f.read(20)
    assert data[:6]==b"\x7fELF\x02\x01", "not ELF64 little endian"
    return struct.unpack_from("<H",data,18)[0]
b=json.loads((P/'binding.json').read_text())
def sha(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
assert sha(P/'runtime.tar.gz') == b['archiveSha256']
assert set(line.split(':')[0].strip() for line in Path('/proc/net/dev').read_text().splitlines()[2:])=={'lo'}
with tempfile.TemporaryDirectory(prefix='standalone-native-') as temp:
    root=Path(temp)
    bin=root/'bin'; bin.mkdir()
    curl=bin/'curl'
    curl.write_text("""#!/bin/sh
set -eu
test "$1" = --disable
out=
url=
proto=
while [ "$#" -gt 0 ]; do
    case "$1" in
        --output) shift; out=$1 ;;
        --proto) shift; proto=$1 ;;
        https://*) url=$1 ;;
        --location|-L) exit 98 ;;
    esac
    shift
done
test "$url" = "$EXPECTED_URL"
test "$proto" = '=https'
test -n "$out"
test -z "$(cat)"
cp "$FIXTURE" "$out"
printf '%s' "${FIXTURE_HTTP:-200}"
""")
    curl.chmod(0o755)
    git=bin/'git'; git.write_text('#!/bin/sh\nexit 97\n'); git.chmod(0o755)
    base=dict(os.environ,PATH=str(bin)+':'+os.environ['PATH'],EXPECTED_URL=b['fixtureUrl'],FIXTURE=str(P/'runtime.tar.gz'))
    specs=[]
    for package in b['packages']:
        zpath=P/package['name']; assert sha(zpath)==package['sha256']
        with zipfile.ZipFile(zpath) as z:
            for name in z.namelist():
                if name.endswith('/scripts/prepare.sh'): specs.append((name,z.read(name)))
    assert len(specs)==4 and len({script for _,script in specs})==1
    for i,(name,script) in enumerate(specs):
        fresh=root/str(i); fresh.mkdir()
        home=fresh/'home'; home.mkdir(); tmp=fresh/'tmp'; tmp.mkdir()
        entry=fresh/'prepare.sh'; entry.write_bytes(script)
        env=dict(base,HOME=str(home),TMPDIR=str(tmp))
        def run(command,**kw):
            proc=subprocess.run(command,cwd=fresh,env=env,text=True,capture_output=True,timeout=120,**kw)
            assert proc.returncode==0, (command,proc.returncode,proc.stderr[-1500:],proc.stdout[-1000:])
            return proc.stdout
        workspace=Path(run(['sh',str(entry)],input='').strip())
        kit=workspace/'mcp-pack'
        assert sha(kit/'portable'/'SHA256SUMS')==b['portableManifestSha256']
        assert sha(kit/'PROFILE-DISTRIBUTION.json')==b['receiptSha256']
        assert not (kit/'integrations').exists()
        bootstrap=kit/'portable'/f'mcp-pack-bootstrap-v2-r19-{arch}'
        assert elf_machine(bootstrap)==machine
        assert elf_machine(kit/'portable'/f'mcp-pack-{arch}')==machine
        command=['sh',str(kit/'mcp-pack')]
        run(command+['init','demo'])
        run(command+['build','demo','-o','bundle'])
        meta=json.loads((fresh/'bundle'/'manifest.json').read_text())
        assert meta['runtimeProfile']=='no-berkeley-db-v2'
        assert elf_machine(fresh/'bundle'/'bin'/f'client-{arch}')==machine
        reply=json.loads(run(['sh',str(fresh/'bundle'/'mcp'),'call','echo','{"text":"standalone-native"}']))
        assert reply['structuredContent']=={'text':'standalone-native'}
        if i==0:
            run(command+['init','needs_ndbm'])
            (fresh/'needs_ndbm'/'implementation.py').write_text('import dbm.ndbm\n\ndef call(tool,args): return args\n')
            bad=subprocess.run(command+['build','needs_ndbm','-o','rejected'],cwd=fresh,env=env,text=True,capture_output=True,timeout=120)
            assert bad.returncode!=0 and not (fresh/'rejected').exists()
            # Exercise the actual standalone lookup path without real data.
            index='mcp-pack-memory-'+'a'*64+'.json'
            payload=json.dumps({'api_tool_source':'files/search','external_connectors_accessed':False,
                          'results':[{'name':index,'surface':'library','library_file_id':'fixture'}],
                          'warnings':[],'next_cursor':None})
            reply=json.loads(run(['sh',str(entry),'--lookup','LP1-'+'a'*32],input=payload))
            assert reply['status']=='needs_library' and index in reply['missingIndexes']
            assert reply['lookup']['batch']=='LP1-'+'a'*32
            reply=json.loads(run(['sh',str(entry),'--learn',index],input=''))
            assert reply['status']=='needs_library' and index in reply['missingIndexes']
            # Verify change at equal archive size is rejected before extraction.
            changed=fresh/'changed.tar.gz'
            shutil.copyfile(P/'runtime.tar.gz',changed)
            with changed.open('r+b') as f: f.seek(-1,2); old=f.read(1); f.seek(-1,2); f.write(bytes([old[0]^1]))
            for overrides in ({'FIXTURE':str(changed)}, {'FIXTURE_HTTP':'302'}):
                before=set(tmp.iterdir())
                denied=subprocess.run(['sh',str(entry)],cwd=fresh,env=dict(env,**overrides),input='',text=True,capture_output=True,timeout=120)
                assert denied.returncode!=0 and not denied.stdout and set(tmp.iterdir())==before, (overrides, denied.returncode, denied.stdout, denied.stderr, len(set(tmp.iterdir())-before))
            # Inspect the guarded Python runtime in a synthetic, private temp directory.
            runtime=kit/'portable'/f'runtime-no-bdb-v2-{arch}.tar.gz'
            extracted=fresh/'python-runtime'; extracted.mkdir()
            with tarfile.open(runtime) as t: t.extractall(extracted,filter='data')
            exe=extracted/'python'/'bin'/'python3.12'
            check='''import dbm, pathlib, tempfile
with tempfile.TemporaryDirectory() as d:
 p=pathlib.Path(d)/"old"; marker=p.with_suffix(".db"); marker.write_bytes(b"synthetic old")
 for mode in ("r","w","c","n"):
  try: dbm.open(str(p),mode)
  except dbm.error: pass
  else: raise AssertionError(mode)
 assert marker.read_bytes()==b"synthetic old" and list(pathlib.Path(d).iterdir())==[marker]
 with dbm.open(str(pathlib.Path(d)/"new"),"c") as new: new[b"k"]=b"v"
 print("HISTORICAL_GUARD_OK")
'''
            assert 'HISTORICAL_GUARD_OK' in run([str(exe),'-I','-B','-c',check])
            print('LOOKUP_LEARN_CORRUPTION_REDIRECT_HISTORICAL_GUARD_OK',flush=True)
        print('STANDALONE_NATIVE_OK',name,flush=True)
print(f'ALL_FOUR_NATIVE_{arch.upper()}_OK',flush=True)
