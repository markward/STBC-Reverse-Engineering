// FUNCTION: STBC 0x00717840  (NiAlloc)
// FUNCTION: STBC 0x00717960  (NiFree)
#pragma once
#include <stddef.h>

// NetImmerse's global allocator. Confirmed offline: NiAlloc is called 4,135 times
// across the corpus, always with a literal size — e.g. NiAlloc(0x10), NiAlloc(0x94),
// NiAlloc(0x28), NiAlloc(0x24), NiAlloc(0xc). That `push <size>; call NiAlloc`
// shape is what a CLASS-SCOPED operator new compiles to.
//
// LOAD-BEARING: every NiRefObject-derived class routes operator new/delete through
// NiAlloc/NiFree, NOT the CRT. If new routes to malloc, EVERY construction site in
// the binary mismatches at once. Give NiMemObject (below) the class-scoped
// operators and derive the world from it.
void* NiAlloc(size_t stSize);
void  NiFree(void* pvMem);

// Base that installs the class-scoped allocator. NI names this NiMemObject; every
// engine object ultimately derives from it, which is why the `push <size>; call
// NiAlloc` pattern appears at every factory.
class NiMemObject
{
public:
    void* operator new(size_t st)    { return NiAlloc(st); }
    void  operator delete(void* pv)  { NiFree(pv); }
};
