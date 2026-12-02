import sys,re,glob,os
root=sys.argv[1]
files=sorted(glob.glob(root+'/venues/*/body.tex')+glob.glob(root+'/venues/*/main.tex')+glob.glob(root+'/common/*.tex')+glob.glob(root+'/common/app/*.tex')+glob.glob(root+'/common/floats/*.tex')+glob.glob(root+'/gen/*.tex'))
for f in files:
    s=open(f).read()
    for m in re.finditer(r'\\PENDING\{',s):
        i=m.end(); d=1
        while d and i<len(s):
            c=s[i]
            if c=='\\': i+=2; continue
            if c=='{': d+=1
            elif c=='}': d-=1
            i+=1
        line=s.count('\n',0,m.start())+1
        if 'newcommand{\\PENDING}' in s[max(0,m.start()-12):m.end()]: continue
        print(f"{os.path.relpath(f,root)}:{line}\t{s[m.end():i-1]!r}")
