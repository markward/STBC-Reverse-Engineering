#pragma once

// NiPoint3 — 3 floats, 12 bytes, no vtable. Layout CONFIRMED offline: the SWIG
// constructor swig_new_NiPoint3 reads PyArg format "fff:new_NiPoint3" — three
// floats (x, y, z), no self pointer. Its operators are inlined at thousands of
// call sites, so two MSVC 6 specifics matter more than the algebra:
//
//   * MSVC 6 has NO reliable NRVO. Returning NiPoint3 BY VALUE produces a hidden
//     return-slot pointer and a copy. That copy IS PRESENT in the original
//     binary — do NOT "optimize" it away. The goal is matching bytes, not clean
//     code.
//
//   * x87 80-bit intermediates make expression ASSOCIATION observable: `a*b + c*d`
//     and `c*d + a*b` emit different instruction order. Transcribe every
//     expression in source order. NEVER reassociate to "simplify".
//
// These two rules are why this is a foundation header and not an afterthought.
class NiPoint3
{
public:
    float x;   // +0x00
    float y;   // +0x04
    float z;   // +0x08

    NiPoint3() {}
    NiPoint3(float fX, float fY, float fZ) { x = fX; y = fY; z = fZ; }

    // Returned by value on purpose — see the no-NRVO note above.
    NiPoint3 operator+(const NiPoint3& p) const
    {
        return NiPoint3(x + p.x, y + p.y, z + p.z);
    }
    NiPoint3 operator-(const NiPoint3& p) const
    {
        return NiPoint3(x - p.x, y - p.y, z - p.z);
    }
    NiPoint3 operator*(float s) const
    {
        return NiPoint3(x * s, y * s, z * s);
    }

    float Dot(const NiPoint3& p) const
    {
        // Source order preserved deliberately — do not reassociate.
        return x * p.x + y * p.y + z * p.z;
    }
};
