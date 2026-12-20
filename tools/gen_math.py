"""Writes the binding's src/math.dz from raylib's raymath.h.

    python3 tools/gen_math.py <raylib's src folder> src/math.dz

then `dz fmt src/math.dz`. The folder is the one `dz fetch` checked raylib out to, under
the user's cache (`dazzle.lock` names the commit).

raylib's vectors, matrix and quaternion are std's `Vec2`, `Vec3`, `Vec4`, `Mat4` and `Quat`
(D-0173 point 6, spec r297). What std's math already does is std's: each raymath function
whose std counterpart computes the same is left out, and `src/std_agrees_test.dz` holds that
each such pair agrees. What std has not, or does otherwise, is here: a method or an associated
function of a trait this module declares for std's type, `Vector2Math` for `Vec2`, and so on,
named after std's names where it can be, or a free function.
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

TY = {"float": "f32", "double": "f32", "int": "i32", "Vector2": "Vec2", "Vector3": "Vec3",
      "Vector4": "Vec4", "Matrix": "Mat4", "Quaternion": "Quat"}
TO = {"Vector2": "m2", "Vector3": "m3", "Vector4": "m4", "Matrix": "mm", "Quaternion": "mq"}
FROM = {"Vector2": "v2", "Vector3": "v3", "Vector4": "v4", "Matrix": "mat", "Quaternion": "quat"}
# raylib's type, std's, and the trait that gives std's what raymath has more.
OWNER = {"Vector2": ("Vec2", "Vector2Math"), "Vector3": ("Vec3", "Vector3Math"),
         "Vector4": ("Vec4", "Vector4Math"), "Matrix": ("Mat4", "MatrixMath"),
         "Quaternion": ("Quat", "QuaternionMath")}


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
# name) an associated function, ("f", name) a free one. None: std's math computes the same,
# by the name `std_agrees_test.dz` checks it under. "hand": written below.
T = {
    "Clamp": None, "Lerp": None, "Normalize": None, "Remap": None, "Wrap": None,
    "FloatEquals": ("f", "float_equals"),
}
for n in ("2", "3", "4"):
    V = f"Vector{n}"
    T.update({
        f"{V}Zero": None, f"{V}One": None, f"{V}Add": None, f"{V}AddValue": ("m", "add_value"),
        f"{V}Subtract": None, f"{V}SubtractValue": ("m", "sub_value"), f"{V}Length": None,
        f"{V}LengthSqr": None, f"{V}DotProduct": None, f"{V}Distance": None,
        f"{V}DistanceSqr": None, f"{V}Scale": None, f"{V}Multiply": None, f"{V}Negate": None,
        f"{V}Divide": None, f"{V}Normalize": None, f"{V}Lerp": None, f"{V}Min": None,
        f"{V}Max": None, f"{V}MoveTowards": None, f"{V}Invert": None,
        # raymath's tolerance grows with the numbers, where std's `approx_eq` takes one.
        f"{V}Equals": ("m", "float_equals"),
    })
for n in ("2", "3"):
    V = f"Vector{n}"
    T.update({
        f"{V}Angle": None, f"{V}Reflect": None, f"{V}Clamp": None, f"{V}Refract": None,
        # std's `clamp_length` takes the longest; raymath's the shortest too.
        f"{V}ClampValue": ("m", "clamp_length_between"),
    })
T.update({
    # A point through a matrix, which std's `Mat4` has for a `Vec3` (`transform_point`).
    "Vector2Transform": ("m", "transformed"), "Vector3Transform": None,
    "Vector2CrossProduct": None, "Vector2LineAngle": ("m", "line_angle"), "Vector2Rotate": None,
    "Vector3CrossProduct": None, "Vector3Perpendicular": ("m", "perpendicular"),
    "Vector3Project": None, "Vector3Reject": None, "Vector3OrthoNormalize": "hand",
    "Vector3RotateByQuaternion": None, "Vector3RotateByAxisAngle": None,
    "Vector3CubicHermite": ("m", "cubic_hermite"), "Vector3Barycenter": ("m", "barycenter"),
    "Vector3Unproject": ("m", "unprojected"), "Vector3ToFloatV": None,
    "MatrixDeterminant": None, "MatrixTrace": ("m", "trace"), "MatrixTranspose": None,
    "MatrixInvert": None, "MatrixIdentity": None, "MatrixAdd": None, "MatrixSubtract": None,
    "MatrixMultiply": None, "MatrixMultiplyValue": None, "MatrixTranslate": None,
    "MatrixScale": None, "MatrixRotate": None, "MatrixRotateX": None, "MatrixRotateY": None,
    "MatrixRotateZ": None,
    "MatrixRotateXYZ": ("s", "Matrix", "rotation_xyz"),
    "MatrixRotateZYX": ("s", "Matrix", "rotation_zyx"),
    "MatrixFrustum": ("s", "Matrix", "frustum"),
    # raylib's depth range is OpenGL's: std's `perspective(…, .MinusOneToOne)` and
    # `orthographic(…, .MinusOneToOne)`.
    "MatrixPerspective": None, "MatrixOrtho": None, "MatrixLookAt": None,
    "MatrixToFloatV": None, "MatrixCompose": None, "MatrixDecompose": None,
    "QuaternionAdd": None, "QuaternionAddValue": ("m", "add_value"), "QuaternionSubtract": None,
    "QuaternionSubtractValue": ("m", "sub_value"), "QuaternionIdentity": None,
    "QuaternionLength": None, "QuaternionNormalize": None, "QuaternionInvert": None,
    "QuaternionMultiply": None, "QuaternionScale": None,
    "QuaternionDivide": ("m", "divide"),
    # raymath's lerp is not normalized, and its nlerp does not take the short way round, as
    # std's `lerp` does.
    "QuaternionLerp": ("m", "lerp_components"), "QuaternionNlerp": ("m", "nlerp"),
    "QuaternionSlerp": None,
    "QuaternionCubicHermiteSpline": ("m", "cubic_hermite_spline"),
    "QuaternionFromVector3ToVector3": None, "QuaternionFromMatrix": None,
    "QuaternionToMatrix": None, "QuaternionFromAxisAngle": None, "QuaternionToAxisAngle": None,
    # raymath turns around x, then y, then z; std's `from_euler` around z, then x, then y.
    "QuaternionFromEuler": ("s", "Quaternion", "from_euler_xyz"),
    "QuaternionToEuler": ("m", "to_euler_xyz"),
    "QuaternionTransform": ("m", "transformed"), "QuaternionEquals": ("m", "float_equals"),
})

missing = set(sigs) - set(T)
assert not missing, f"no entry for {sorted(missing)}"
assert not set(T) - set(sigs), f"not in raymath: {sorted(set(T) - set(sigs))}"

ORDER = ["Vector2", "Vector3", "Vector4", "Matrix", "Quaternion"]
# Each: (the trait's declaration, the implementation's), as lists of lines.
methods = {o: [] for o in ORDER}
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
        head = f"fn {spec[1]}({params}) -> {ret_ty(cname)}"
    elif kind == "s":
        owner = spec[1]
        params = ", ".join(f"{pname(n, True)}: {TY[t]}" for t, n in ps)
        args = [pname(n, True) for _, n in ps]
        head = f"fn {spec[2]}({params}) -> {ret_ty(cname)}"
    else:
        params = ", ".join(f"{pname(n, True)}: {TY[t]}" for t, n in ps)
        args = [pname(n, True) for _, n in ps]
        free.append(doc(cname) + [f"pub fn {spec[1]}({params}) -> {ret_ty(cname)} {{",
                                   f"    return {call(cname, args)}", "}"])
        continue
    decl = ["    " + l for l in doc(cname, width=88)] + [f"    {head}"]
    body = [f"    {head} {{", f"        return {call(cname, args)}", "    }"]
    methods[owner].append((decl, body))

# By hand: what passes a pointer.
ortho = "fn ortho_normalize(a: &mut Vec3, b: &mut Vec3)"
methods["Vector3"].append((
    ["    /// Makes `a` normal and `b` normal and at right angles to it, in the plane they span.",
     "    ///", "    /// raymath's `Vector3OrthoNormalize`.", f"    {ortho}"],
    [f"    {ortho} {{", "        let mut ca = m3(a)", "        let mut cb = m3(b)",
     "        rmath::Vector3OrthoNormalize(&mut ca, &mut cb)", "        a = v3(ca)",
     "        b = v3(cb)", "    }"],
))

o = []
w = o.append
w("// raymath, the vector, matrix and quaternion math raylib compiles into itself, on std's")
w("// `Vec2`, `Vec3`, `Vec4`, `Mat4` and `Quat`, which are raylib's vectors, matrix and")
w("// quaternion here (D-0173 point 6). What std's math does is std's: each raymath function")
w("// it computes the same is left out, and `std_agrees_test.dz` holds each pair alike. What")
w("// std has not, or does otherwise, is a trait of this module's for std's type, so")
w("// `v.line_angle(end)` and `Mat4::frustum(…)` are called as std's own methods are. Generated")
w("// from `raymath.h` by `tools/gen_math.py`, whose table says where each function went.")
w("")
for t, c, fs in [("Vector2", "Vector2", "xy"), ("Vector3", "Vector3", "xyz"), ("Vector4", "Vector4", "xyzw"),
                 ("Quaternion", "Vector4", "xyzw")]:
    to, fr, s = TO[t], FROM[t], TY[t]
    w(f"fn {to}(v: {s}) -> rmath::{c} {{")
    w(f"    return rmath::{c}{{ {', '.join(f'{f}: v.{f}' for f in fs)} }}")
    w("}")
    w("")
    w(f"fn {fr}(v: rmath::{c}) -> {s} {{")
    w(f"    return {s}{{ {', '.join(f'{f}: v.{f}' for f in fs)} }}")
    w("}")
    w("")
MF = [f"m{i}" for i in (0, 4, 8, 12, 1, 5, 9, 13, 2, 6, 10, 14, 3, 7, 11, 15)]
w("// raylib's `Matrix` is `Mat4`'s matrix, its `m0` to `m3` the first column, `cols[0]`; it")
w("// declares its fields a row at a time, so the two are copied element by element.")
w("fn mm(m: Mat4) -> rmath::Matrix {")
w("    return rmath::Matrix{")
for f in MF:
    i = int(f[1:])
    w(f"        {f}: m.cols[{i // 4}].{'xyzw'[i % 4]},")
w("    }")
w("}")
w("")
w("fn mat(m: rmath::Matrix) -> Mat4 {")
w("    return Mat4{ cols: [")
for c in range(4):
    a, b, cc, d = (f"m.m{c * 4 + r}" for r in range(4))
    w(f"        Vec4{{ x: {a}, y: {b}, z: {cc}, w: {d} }},")
w("    ] }")
w("}")
w("")
for f in free:
    o.extend(f)
    w("")
for owner in ORDER:
    s, trait = OWNER[owner]
    w(f"/// What raymath does with `{s}`, raylib's `{owner}`, that `std`'s `{s}` does not.")
    w(f"pub trait {trait} {{")
    for k, (decl, _) in enumerate(methods[owner]):
        o.extend(decl)
        if k + 1 < len(methods[owner]):
            w("")
    w("}")
    w("")
    w(f"impl {trait} for {s} {{")
    for k, (_, body) in enumerate(methods[owner]):
        o.extend(body)
        if k + 1 < len(methods[owner]):
            w("")
    w("}")
    w("")
open(OUT, "w").write("\n".join(o).rstrip("\n") + "\n")
print(f"{len([1 for v in T.values() if v])} of {len(sigs)} raymath functions bound, "
      f"{len([1 for v in T.values() if v is None])} left to std")
