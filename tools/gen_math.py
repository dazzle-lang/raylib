"""Writes the binding's src/math.dz from raylib's raymath.h.

    python3 tools/gen_math.py <raylib's src folder> src/math.dz

then `dz fmt src/math.dz`. The folder is the one `dz fetch` checked raylib out to, under
the user's cache (`dazzle.lock` names the commit).

Each raymath function gets a Dazzle name, after std's math where std has the operation
(normalized, inverse, look_at, from_axis_angle), as a method, an associated function, a free
function or an operator. What vector.dz already does by hand is left to it.
"""
import re
import sys
import textwrap

R, OUT = sys.argv[1], sys.argv[2]

src = open(f"{R}/raymath.h").read().splitlines()
sigs, docs = {}, {}
for i, line in enumerate(src):
    m = re.match(r"RMAPI\s+(.+?)\s+(\w+)\((.*)\)\s*$", line)
    if not m:
        continue
    ret, name, params = m.groups()
    ps = []
    for p in params.split(","):
        p = p.replace("const ", "").strip()
        if p in ("void", ""):
            continue
        t, n = p.rsplit(" ", 1)
        ps.append((t.strip(), n))
    sigs[name] = (ret, ps)
    j = i - 1
    while j >= 0 and src[j].startswith("//"):
        j -= 1
    docs[name] = " ".join(s[2:].strip() for s in src[j + 1 : i])

TY = {"float": "f32", "double": "f32", "int": "i32", "Vector2": "Vector2", "Vector3": "Vector3",
      "Vector4": "Vector4", "Matrix": "Matrix", "Quaternion": "Quaternion"}
TO = {"Vector2": "m2", "Vector3": "m3", "Vector4": "m4", "Matrix": "mm", "Quaternion": "mq"}
FROM = {"Vector2": "v2", "Vector3": "v3", "Vector4": "v4", "Matrix": "mat", "Quaternion": "quat"}


def to_c(t, e):
    if t in TO:
        return f"{TO[t]}({e})"
    if t == "double":
        return f"{e} as f64"
    return e


def from_c(t, e, equals=False):
    if equals:
        return f"{e} != 0"
    if t in FROM:
        return f"{FROM[t]}({e})"
    return e


def snake(n):
    n = {"nearPlane": "near", "farPlane": "far", "fovY": "fov_y"}.get(n, n)
    return re.sub(r"(?<=[a-z0-9])([A-Z])", r"_\1", n).lower()


OTHER = {"v2", "q2", "right", "q"}


def pname(n, first=False):
    if not first and n in OTHER:
        return "other"
    return snake(n)


# What each function is: ("m", name) a method of its first parameter's type, ("s", Owner,
# name) an associated function, ("f", name) a free one, ("op", Owner, Trait, Rhs, method,
# swap) an operator. None: vector.dz has it, or std's f32 does, or no program needs it.
T = {
    "Clamp": None, "Lerp": None, "Normalize": ("f", "normalize"), "Remap": ("f", "remap"),
    "Wrap": ("f", "wrap"), "FloatEquals": ("f", "float_equals"),
}
for n in ("2", "3"):
    V = f"Vector{n}"
    T.update({
        f"{V}Zero": None, f"{V}One": ("s", V, "one"), f"{V}Add": None,
        f"{V}AddValue": ("op", V, "Add", "f32", "add", False), f"{V}Subtract": None,
        f"{V}SubtractValue": ("op", V, "Sub", "f32", "sub", False), f"{V}Length": None,
        f"{V}LengthSqr": None, f"{V}DotProduct": None, f"{V}Distance": None,
        f"{V}DistanceSqr": ("m", "distance_squared"), f"{V}Angle": ("m", "angle"),
        f"{V}Scale": None, f"{V}Multiply": ("op", V, "Mul", V, "mul", False), f"{V}Negate": None,
        f"{V}Divide": ("op", V, "Div", V, "div", False), f"{V}Normalize": None,
        f"{V}Transform": ("op", "Matrix", "Mul", V, "mul", True), f"{V}Lerp": None,
        f"{V}Reflect": ("m", "reflected"), f"{V}Min": ("m", "min"), f"{V}Max": ("m", "max"),
        f"{V}MoveTowards": ("m", "move_towards"), f"{V}Invert": ("m", "inverted"),
        f"{V}Clamp": ("m", "clamped"), f"{V}ClampValue": ("m", "clamped_length"),
        f"{V}Equals": ("m", "approx_eq"), f"{V}Refract": ("m", "refracted"),
    })
T.update({
    "Vector2CrossProduct": ("m", "cross"), "Vector2LineAngle": ("m", "line_angle"),
    "Vector2Rotate": None,
    "Vector3CrossProduct": None, "Vector3Perpendicular": ("m", "perpendicular"),
    "Vector3Project": ("m", "projected"), "Vector3Reject": ("m", "rejected"),
    "Vector3OrthoNormalize": "hand", "Vector3RotateByQuaternion": ("op", "Quaternion", "Mul", "Vector3", "mul", True),
    "Vector3RotateByAxisAngle": ("m", "rotated_around"), "Vector3CubicHermite": ("m", "cubic_hermite"),
    "Vector3Barycenter": ("m", "barycenter"), "Vector3Unproject": ("m", "unprojected"),
    "Vector3ToFloatV": None,
})
V = "Vector4"
T.update({
    "Vector4Zero": ("s", V, "zero"), "Vector4One": ("s", V, "one"),
    "Vector4Add": ("op", V, "Add", V, "add", False), "Vector4AddValue": ("op", V, "Add", "f32", "add", False),
    "Vector4Subtract": ("op", V, "Sub", V, "sub", False), "Vector4SubtractValue": ("op", V, "Sub", "f32", "sub", False),
    "Vector4Length": ("m", "length"), "Vector4LengthSqr": ("m", "length_squared"),
    "Vector4DotProduct": ("m", "dot"), "Vector4Distance": ("m", "distance"),
    "Vector4DistanceSqr": ("m", "distance_squared"), "Vector4Scale": ("op", V, "Mul", "f32", "mul", False),
    "Vector4Multiply": ("op", V, "Mul", V, "mul", False), "Vector4Negate": ("op", V, "Neg", None, "neg", False),
    "Vector4Divide": ("op", V, "Div", V, "div", False), "Vector4Normalize": ("m", "normalized"),
    "Vector4Min": ("m", "min"), "Vector4Max": ("m", "max"), "Vector4Lerp": ("m", "lerp"),
    "Vector4MoveTowards": ("m", "move_towards"), "Vector4Invert": ("m", "inverted"),
    "Vector4Equals": ("m", "approx_eq"),
    "MatrixDeterminant": ("m", "determinant"), "MatrixTrace": ("m", "trace"),
    "MatrixTranspose": ("m", "transpose"), "MatrixInvert": ("m", "inverse"),
    "MatrixIdentity": ("s", "Matrix", "identity"),
    "MatrixAdd": ("op", "Matrix", "Add", "Matrix", "add", False),
    "MatrixSubtract": ("op", "Matrix", "Sub", "Matrix", "sub", False),
    "MatrixMultiply": ("op", "Matrix", "Mul", "Matrix", "mul", True),
    "MatrixMultiplyValue": ("op", "Matrix", "Mul", "f32", "mul", False),
    "MatrixTranslate": "hand", "MatrixScale": "hand",
    "MatrixRotate": ("s", "Matrix", "rotation"), "MatrixRotateX": ("s", "Matrix", "rotation_x"),
    "MatrixRotateY": ("s", "Matrix", "rotation_y"), "MatrixRotateZ": ("s", "Matrix", "rotation_z"),
    "MatrixRotateXYZ": ("s", "Matrix", "rotation_xyz"), "MatrixRotateZYX": ("s", "Matrix", "rotation_zyx"),
    "MatrixFrustum": ("s", "Matrix", "frustum"), "MatrixPerspective": ("s", "Matrix", "perspective"),
    "MatrixOrtho": ("s", "Matrix", "orthographic"), "MatrixLookAt": ("s", "Matrix", "look_at"),
    "MatrixToFloatV": None, "MatrixCompose": ("s", "Matrix", "compose"), "MatrixDecompose": "hand",
    "QuaternionAdd": ("op", "Quaternion", "Add", "Quaternion", "add", False),
    "QuaternionAddValue": ("op", "Quaternion", "Add", "f32", "add", False),
    "QuaternionSubtract": ("op", "Quaternion", "Sub", "Quaternion", "sub", False),
    "QuaternionSubtractValue": ("op", "Quaternion", "Sub", "f32", "sub", False),
    "QuaternionIdentity": ("s", "Quaternion", "identity"), "QuaternionLength": ("m", "length"),
    "QuaternionNormalize": ("m", "normalized"), "QuaternionInvert": ("m", "inverse"),
    "QuaternionMultiply": ("op", "Quaternion", "Mul", "Quaternion", "mul", False),
    "QuaternionScale": ("op", "Quaternion", "Mul", "f32", "mul", False),
    "QuaternionDivide": ("op", "Quaternion", "Div", "Quaternion", "div", False),
    "QuaternionLerp": ("m", "lerp"), "QuaternionNlerp": ("m", "nlerp"), "QuaternionSlerp": ("m", "slerp"),
    "QuaternionCubicHermiteSpline": ("m", "cubic_hermite_spline"),
    "QuaternionFromVector3ToVector3": ("s", "Quaternion", "between"),
    "QuaternionFromMatrix": ("s", "Quaternion", "from_matrix"), "QuaternionToMatrix": ("m", "to_matrix"),
    "QuaternionFromAxisAngle": ("s", "Quaternion", "from_axis_angle"), "QuaternionToAxisAngle": "hand",
    "QuaternionFromEuler": ("s", "Quaternion", "from_euler"), "QuaternionToEuler": ("m", "to_euler"),
    "QuaternionTransform": ("m", "transformed"), "QuaternionEquals": ("m", "approx_eq"),
})

missing = set(sigs) - set(T)
assert not missing, f"no entry for {sorted(missing)}"
assert not set(T) - set(sigs), f"not in raymath: {sorted(set(T) - set(sigs))}"

ORDER = ["Vector2", "Vector3", "Vector4", "Matrix", "Quaternion"]
methods = {o: [] for o in ORDER}
ops = []
free = []


def doc(cname, extra="", width=92):
    """A doc comment: raymath's own, each NOTE a paragraph, wrapped to `width`."""
    paras = []
    for d in docs.get(cname, "").split(" NOTE: "):
        if d:
            d = d[0].upper() + d[1:]
            paras.append(d if d.endswith(".") else d + ".")
    if extra:
        paras.append(extra)
    paras.append(f"raymath's `{cname}`.")
    out = []
    for i, p in enumerate(paras):
        if i:
            out.append("///")
        out.extend(f"/// {l}" for l in textwrap.wrap(p, width, break_on_hyphens=False))
    return out


def call(cname, args):
    ret, ps = sigs[cname]
    inner = f"rmath::{cname}({', '.join(to_c(t, a) for (t, _), a in zip(ps, args))})"
    return from_c(ret, inner, equals=cname.endswith("Equals"))


def ret_ty(cname):
    ret = sigs[cname][0]
    return "bool" if cname.endswith("Equals") else TY[ret]


for cname, spec in T.items():
    if spec is None or spec == "hand":
        continue
    ret, ps = sigs[cname]
    kind = spec[0]
    if kind == "m":
        owner = ps[0][0]
        rest = ps[1:]
        params = ", ".join(["&self"] + [f"{pname(n)}: {TY[t]}" for t, n in rest])
        args = ["self"] + [pname(n) for _, n in rest]
        body = [f"    pub fn {spec[1]}({params}) -> {ret_ty(cname)} {{",
                f"        return {call(cname, args)}", "    }"]
        methods[owner].append(["    " + l for l in doc(cname, width=88)] + body)
    elif kind == "s":
        owner = spec[1]
        params = ", ".join(f"{pname(n, True)}: {TY[t]}" for t, n in ps)
        args = [pname(n, True) for _, n in ps]
        body = [f"    pub fn {spec[2]}({params}) -> {ret_ty(cname)} {{",
                f"        return {call(cname, args)}", "    }"]
        methods[owner].append(["    " + l for l in doc(cname, width=88)] + body)
    elif kind == "f":
        params = ", ".join(f"{pname(n, True)}: {TY[t]}" for t, n in ps)
        args = [pname(n, True) for _, n in ps]
        free.append(doc(cname) + [f"pub fn {spec[1]}({params}) -> {ret_ty(cname)} {{",
                                   f"    return {call(cname, args)}", "}"])
    elif kind == "op":
        _, owner, trait, rhs, meth, swap = spec
        out = ret_ty(cname)
        head = f"impl {trait} for {owner}" if rhs in (owner, None) else f"impl {trait}<{rhs}> for {owner}"
        extra = ""
        if cname == "MatrixMultiply":
            extra = "`a * b` applies `b`, then `a`, as `std`'s `Mat4` does: raymath's `MatrixMultiply(a, b)` is `b * a`."
        elif swap:
            extra = f"`m * v` is raymath's `{cname}(v, m)`." if owner == "Matrix" else f"`q * v` is raymath's `{cname}(v, q)`."
        if rhs is None:
            sig = f"    fn {meth}(&self) -> {out} {{"
            args = ["self"]
        else:
            sig = f"    fn {meth}(&self, rhs: {rhs}) -> {out} {{"
            args = ["rhs", "self"] if swap else ["self", "rhs"]
        ops.append(doc(cname, extra) + [head + " {", f"    type Output = {out}", sig,
                                        f"        return {call(cname, args)}", "    }", "}"])

# By hand: what passes a pointer, and Matrix's constructors from a Vector3, as std's are.
methods["Vector3"].append([
    "    /// Makes `a` normal and `b` normal and at right angles to it, in the plane they span.",
    "    ///",
    "    /// raymath's `Vector3OrthoNormalize`.",
    "    pub fn ortho_normalize(a: &mut Vector3, b: &mut Vector3) {",
    "        let mut ca = m3(a)",
    "        let mut cb = m3(b)",
    "        rmath::Vector3OrthoNormalize(&mut ca, &mut cb)",
    "        a = v3(ca)",
    "        b = v3(cb)",
    "    }",
])
methods["Matrix"][0:0] = [[
    "    /// Moves by `v`.", "    ///", "    /// raymath's `MatrixTranslate`.",
    "    pub fn translation(v: Vector3) -> Matrix {",
    "        return mat(rmath::MatrixTranslate(v.x, v.y, v.z))", "    }",
], [
    "    /// Scales by `v`.", "    ///", "    /// raymath's `MatrixScale`.",
    "    pub fn scaling(v: Vector3) -> Matrix {",
    "        return mat(rmath::MatrixScale(v.x, v.y, v.z))", "    }",
]]
methods["Matrix"].append([
    "    /// The translation, rotation and scale `compose` makes this of.",
    "    ///",
    "    /// raymath's `MatrixDecompose`.",
    "    pub fn decompose(&self) -> (Vector3, Quaternion, Vector3) {",
    "        let mut t = m3(Vector3{ x: 0, y: 0, z: 0 })",
    "        let mut r = mq(Quaternion::identity())",
    "        let mut s = m3(Vector3{ x: 0, y: 0, z: 0 })",
    "        rmath::MatrixDecompose(mm(self), &mut t, &mut r, &mut s)",
    "        return (v3(t), quat(r), v3(s))",
    "    }",
])
methods["Quaternion"].append([
    "    /// The axis it turns around, and by how many radians.",
    "    ///",
    "    /// raymath's `QuaternionToAxisAngle`.",
    "    pub fn to_axis_angle(&self) -> (Vector3, f32) {",
    "        let mut axis = m3(Vector3{ x: 0, y: 0, z: 0 })",
    "        let mut angle: f32 = 0",
    "        rmath::QuaternionToAxisAngle(mq(self), &mut axis, &mut angle)",
    "        return (v3(axis), angle)",
    "    }",
])

STD = {
    "Vector4": ("Vec4", "vec4", ["x", "y", "z", "w"]),
    "Quaternion": ("Quat", "quat", ["x", "y", "z", "w"]),
}

o = []
w = o.append
w("// raymath, the vector, matrix and quaternion math raylib compiles into itself: each of its")
w("// functions by a name after `std`'s math (spec §14.4), as a method, an operator or a free")
w("// function, each saying which raymath function it is. Generated from `raymath.h` by")
w("// `tools/gen_math.py`, whose table names each; what `vector.dz` does by hand for")
w("// `Vector2` and `Vector3` is left to it, and `Clamp` and `Lerp` to `f32`'s own `clamp`")
w("// and `lerp`.")
w("")
w("/// raymath's `Quaternion`: a rotation, `x`, `y` and `z` its axis scaled by the sine of half")
w("/// its angle, `w` the cosine. The identity is `{ x: 0, y: 0, z: 0, w: 1 }`.")
w("pub struct Quaternion {")
for f in "xyzw":
    w(f"    pub {f}: f32")
w("}")
w("")
for t, c, fs in [("Vector2", "Vector2", "xy"), ("Vector3", "Vector3", "xyz"), ("Vector4", "Vector4", "xyzw"),
                 ("Quaternion", "Vector4", "xyzw")]:
    to, fr = TO[t], FROM[t]
    w(f"fn {to}(v: {t}) -> rmath::{c} {{")
    w(f"    return rmath::{c}{{ {', '.join(f'{f}: v.{f}' for f in fs)} }}")
    w("}")
    w("")
    w(f"fn {fr}(v: rmath::{c}) -> {t} {{")
    w(f"    return {t}{{ {', '.join(f'{f}: v.{f}' for f in fs)} }}")
    w("}")
    w("")
MF = [f"m{i}" for i in (0, 4, 8, 12, 1, 5, 9, 13, 2, 6, 10, 14, 3, 7, 11, 15)]
w("fn mm(m: Matrix) -> rmath::Matrix {")
w("    return rmath::Matrix{")
for f in MF:
    w(f"        {f}: m.{f},")
w("    }")
w("}")
w("")
w("fn mat(m: rmath::Matrix) -> Matrix {")
w("    return Matrix{")
for f in MF:
    w(f"        {f}: m.{f},")
w("    }")
w("}")
w("")
for f in free:
    o.extend(f)
    w("")
for owner in ORDER:
    w(f"impl {owner} {{")
    if owner in STD:
        s, low, fs = STD[owner]
        w(f"    /// `std`'s `{s}`, for what this one does not do.")
        w(f"    pub fn to_{low}(&self) -> {s} {{")
        w(f"        return {s}{{ {', '.join(f'{f}: {f}' for f in fs)} }}")
        w("    }")
        w("")
        w(f"    pub fn from_{low}(v: {s}) -> {owner} {{")
        w(f"        return {owner}{{ {', '.join(f'{f}: v.{f}' for f in fs)} }}")
        w("    }")
        w("")
    if owner == "Matrix":
        w("    /// `std`'s `Mat4`, whose columns are this one's `m0` to `m3`, `m4` to `m7`, and so on.")
        w("    pub fn to_mat4(&self) -> Mat4 {")
        w("        return Mat4{ cols: [")
        for c in range(4):
            a, b, cc, d = (f"m{c * 4 + r}" for r in range(4))
            w(f"            Vec4{{ x: {a}, y: {b}, z: {cc}, w: {d} }},")
        w("        ] }")
        w("    }")
        w("")
        w("    pub fn from_mat4(m: Mat4) -> Matrix {")
        w("        return Matrix{")
        for f in MF:
            i = int(f[1:])
            w(f"            {f}: m.cols[{i // 4}].{'xyzw'[i % 4]},")
        w("        }")
        w("    }")
        w("")
    for k, m in enumerate(methods[owner]):
        o.extend(m)
        if k + 1 < len(methods[owner]):
            w("")
    w("}")
    w("")
for t, fs in [("Vector4", "xyzw"), ("Quaternion", "xyzw"), ("Matrix", None)]:
    w(f"impl Eq for {t} {{")
    w(f"    fn eq(&self, rhs: &{t}) -> bool {{")
    if fs:
        w(f"        return {' && '.join(f'{f} == rhs.{f}' for f in fs)}")
    else:
        rows = [" && ".join(f"{f} == rhs.{f}" for f in MF[i : i + 4]) for i in range(0, 16, 4)]
        w("        return " + rows[0] + " &&")
        for k, r in enumerate(rows[1:]):
            w("            " + r + (" &&" if k < 2 else ""))
    w("    }")
    w("}")
    w("")
for k, op in enumerate(ops):
    o.extend(op)
    if k + 1 < len(ops):
        w("")
open(OUT, "w").write("\n".join(o) + "\n")
print(f"{len([1 for v in T.values() if v])} of {len(sigs)} raymath functions bound, {len(ops)} operators")
