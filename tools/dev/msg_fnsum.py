import sys,re
lines=open('notes/survey/msg/expander_dis.txt').read().split('\n')
starts=[i for i,l in enumerate(lines) if re.search(r'addiu    \$sp, \$sp, -',l)]
for a in sys.argv[1:]:
    i0=next(i for i,l in enumerate(lines) if l.startswith(a))
    i1=min([s for s in starts if s>i0]+[len(lines)])
    out=[]
    for l in lines[i0:i1]:
        m=re.search(r'(jal|jalr|slti|sltiu|addiu|beq|bne|lbu|lw|lhu|sw|sb|ori|andi)\s+(.*)',l)
        if not m: continue
        if m.group(1) in('jal','jalr'): out.append('CALL '+m.group(2))
        elif m.group(1) in ('slti','sltiu'): out.append('<'+m.group(2).split(',')[-1].strip())
        elif m.group(1)=='addiu' and '$sp' not in l and '$zero' in l: out.append('='+m.group(2).split(',')[-1].strip())
        elif m.group(1)=='addiu' and '$sp' not in l and '-0x' in l: out.append('sub'+m.group(2).split(',')[-1].strip())
    print(a,i1-i0,'instr:',' '.join(out))
