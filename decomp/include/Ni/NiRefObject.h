#pragma once
#include "NiMemManager.h"

// NiRefObject — the intrusively ref-counted base of the NI object world.
// Layout (NI 3.1): vtable at +0x00, m_uiRefCount at +0x04. sizeof == 0x08,
// matching the verified NiObject size (0x08) in the design spec.
//
// DecRefCount deletes the object (via the virtual destructor at the LAST vtable
// slot — slot 10 on NiObject, /GR- so no COL) when the count hits zero. The
// increment/decrement are inlined at thousands of call sites through NiPointer
// (see NiSmartPointer.h); getting their body wrong mismatches all of them.
class NiRefObject : public NiMemObject
{
public:
    NiRefObject() : m_uiRefCount(0) {}
    virtual ~NiRefObject() {}

    void IncRefCount() { ++m_uiRefCount; }
    void DecRefCount()
    {
        if (--m_uiRefCount == 0)
            delete this;   // virtual dtor at the final vtable slot
    }

    unsigned int GetRefCount() const { return m_uiRefCount; }

protected:
    unsigned int m_uiRefCount;   // +0x04
};
