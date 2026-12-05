"""Los datos de movimiento de SC2 (pieza 28, parte 0) y su script (intérprete 0x9A0B0)."""
import struct, sys
sys.path.insert(0, '/home/claude/sc2'); sys.path.insert(0, '/home/claude/sc2/repo/tools/guests')
import olnk

OPS = {0: ('nop', 0), 1: ('enter', 2), 2: ('end', 0), 3: ('jmp3', 2), 4: ('jmp4', 2), 5: ('retpop', 0), 6: ('end6', 0),
       7: ('abortpop', 0), 8: ('abort', 0), 9: ('imm', 2), 10: ('ld', 2), 11: ('imm11', 2), 12: ('add', 0),
       13: ('sub', 0), 14: ('mul', 0), 15: ('div', 0), 16: ('mod', 0), 17: ('neg', 0), 18: ('inc', 2), 19: ('dec', 2),
       20: ('and', 0), 21: ('or', 0), 22: ('not', 0), 23: ('shl', 0), 24: ('sar', 0), 25: ('st', 2), 26: ('st+', 2),
       27: ('st-', 2), 28: ('st*', 2), 29: ('st/', 2), 30: ('st%', 2), 31: ('eq', 0), 32: ('ne', 0), 33: ('lt', 0),
       34: ('le', 0), 35: ('gt', 0), 36: ('ge', 0), 37: ('call', 2), 38: ('push', 0), 39: ('pop', 0), 40: ('jz', 2),
       41: ('jnz', 2), 42: ('jmp', 2)}


def parts(path):
    return olnk.pack_parts(open(path, 'rb').read())


class Moves:
    def __init__(self, p0):
        self.d = bytes(p0)
        self.n = struct.unpack_from('<H', self.d, 2)[0]
        self.sec = struct.unpack_from('<8I', self.d, 0x30)
        self.A = self.sec[0]

    def rec(self, i):
        return self.d[self.A + 96 * i: self.A + 96 * (i + 1)]

    def motion(self, i):
        return struct.unpack_from('<H', self.rec(i), 0)[0]

    def script_off(self, i):
        return struct.unpack_from('<I', self.rec(i), 0x50)[0]

    def script(self, i):
        return self.sec[1] + self.script_off(i)


def dis(d, start, maxlen=4000, stop_at_end=True):
    out = []; pc = start; seen_end = False
    while pc < start + maxlen and pc < len(d):
        b = d[pc]; op = b & 0x7f; push = bool(b & 0x80)
        if op not in OPS:
            out.append((pc, '??%02x' % b, None)); pc += 1; continue
        name, nb = OPS[op]
        arg = None
        if op == 37:
            arg = (d[pc + 1], d[pc + 2])
        elif nb == 2:
            arg = (d[pc + 1] << 8) | d[pc + 2]
        out.append((pc - start, name + ('^' if push else ''), arg))
        pc += 1 + nb
        if op in (2, 5, 6, 7, 8) and stop_at_end:
            break
    return out


def script_range(M, i):
    o = M.script_off(i)
    offs = sorted(set(M.script_off(k) for k in range(M.n)))
    nxt = [x for x in offs if x > o]
    end = nxt[0] if nxt else (M.sec[2] - M.sec[1])
    return M.sec[1] + o, M.sec[1] + end


def dis_rec(M, i):
    a, b = script_range(M, i)
    return V_dis_all(M.d, a, b)


def V_dis_all(d, a, b):
    out = []; pc = a
    while pc < b:
        byte = d[pc]; op = byte & 0x7f; push = bool(byte & 0x80)
        if op not in OPS:
            out.append((pc - a, '??%02x' % byte, None)); pc += 1; continue
        name, nb = OPS[op]
        arg = (d[pc + 1], d[pc + 2]) if op == 37 else ((d[pc + 1] << 8) | d[pc + 2] if nb == 2 else None)
        out.append((pc - a, name + ('^' if push else ''), arg)); pc += 1 + nb
    return out


NAMEOP = {}
for _k, (_n, _b) in OPS.items():
    NAMEOP.setdefault(_n, _k)
JUMPS = {'jmp', 'jmp3', 'jmp4', 'jz', 'jnz'}


def assemble(ins):
    """ins: [(name, arg)] with jump args as instruction indices ('L', i) or raw offsets. Returns bytes."""
    # sizes
    sizes = []
    for name, arg in ins:
        base = name.rstrip('^'); op = NAMEOP[base] if base != 'jmp' else (42 if not isinstance(arg, tuple) or True else 3)
        sizes.append(1 + OPS[op][1])
    pos = [0]
    for s in sizes: pos.append(pos[-1] + s)
    out = bytearray()
    for (name, arg) in ins:
        push = name.endswith('^'); base = name.rstrip('^')
        op = NAMEOP[base]
        out.append(op | (0x80 if push else 0))
        nb = OPS[op][1]
        if op == 37:
            out += bytes(arg)
        elif nb == 2:
            v = arg
            if isinstance(arg, tuple) and arg[0] == 'L':
                v = pos[arg[1]]
            out += bytes([(v >> 8) & 0xff, v & 0xff])
    return bytes(out)
