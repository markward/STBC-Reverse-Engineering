#pragma once
#include "NiRefObject.h"

// NiPointer<T> — NI's intrusive smart pointer. Its assignment operator is inlined
// at thousands of call sites across the whole binary (engine AND game), so its
// body is one of the two highest-blast-radius decisions in the project.
//
// ORDER IS LOAD-BEARING: increment the NEW object BEFORE decrementing the OLD one.
// This is the self-assignment-safe ordering, and the original has NO explicit
// `this != &other` guard. Reversing the two lines — or adding a guard — mismatches
// thousands of sites at once. (Canonical NetImmerse idiom; Phase 1 confirms the
// exact instruction order against reccmp.)
template <class T>
class NiPointer
{
public:
    NiPointer(T* pkObject = 0)
    {
        m_pkObject = pkObject;
        if (m_pkObject)
            m_pkObject->IncRefCount();
    }

    NiPointer(const NiPointer& ptr)
    {
        m_pkObject = ptr.m_pkObject;
        if (m_pkObject)
            m_pkObject->IncRefCount();
    }

    ~NiPointer()
    {
        if (m_pkObject)
            m_pkObject->DecRefCount();
    }

    NiPointer& operator=(T* pkObject)
    {
        // inc-before-dec, no self-assignment guard — see the header comment.
        if (pkObject)
            pkObject->IncRefCount();
        if (m_pkObject)
            m_pkObject->DecRefCount();
        m_pkObject = pkObject;
        return *this;
    }

    NiPointer& operator=(const NiPointer& ptr)
    {
        if (ptr.m_pkObject)
            ptr.m_pkObject->IncRefCount();
        if (m_pkObject)
            m_pkObject->DecRefCount();
        m_pkObject = ptr.m_pkObject;
        return *this;
    }

    operator T*() const   { return m_pkObject; }
    T& operator*() const  { return *m_pkObject; }
    T* operator->() const { return m_pkObject; }

protected:
    T* m_pkObject;
};
