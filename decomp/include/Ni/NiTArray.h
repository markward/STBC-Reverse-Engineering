#pragma once
#include "NiMemManager.h"

// NiTArray<T> — NI's growable array. Its element access and Add() are inlined at
// hundreds of call sites, so the growth policy must match exactly.
//
// Layout (NI 3.1): m_pBase (+0x00), m_uiMaxSize (+0x04), m_uiSize (+0x08),
// m_uiGrowBy (+0x0C). The allocation goes through NiAlloc — confirmed by
// NiTPointerArray::SetSize at 0x00454C90, which calls NiAlloc/NiFree.
//
// Add() appends at m_uiSize, growing by m_uiGrowBy when full. The exact grow
// arithmetic (new max = old max + grow-by) is the canonical NI form; Phase 1
// confirms against reccmp.
template <class T>
class NiTArray : public NiMemObject
{
public:
    NiTArray(unsigned int uiMaxSize = 0, unsigned int uiGrowBy = 1)
    {
        m_pBase     = 0;
        m_uiMaxSize = uiMaxSize;
        m_uiSize    = 0;
        m_uiGrowBy  = uiGrowBy;
        if (m_uiMaxSize)
            m_pBase = (T*)NiAlloc(sizeof(T) * m_uiMaxSize);
    }

    ~NiTArray() { NiFree(m_pBase); }

    unsigned int GetSize() const { return m_uiSize; }
    T&       operator[](unsigned int i)       { return m_pBase[i]; }
    const T& operator[](unsigned int i) const { return m_pBase[i]; }

    void Add(const T& element)
    {
        if (m_uiSize == m_uiMaxSize)
            SetSize(m_uiMaxSize + m_uiGrowBy);
        m_pBase[m_uiSize] = element;
        ++m_uiSize;
    }

    // FUNCTION: STBC 0x00454c90   (NiTPointerArray::SetSize — allocation shape)
    void SetSize(unsigned int uiNewMax)
    {
        T* pNew = (T*)NiAlloc(sizeof(T) * uiNewMax);
        for (unsigned int i = 0; i < m_uiSize; ++i)
            pNew[i] = m_pBase[i];
        NiFree(m_pBase);
        m_pBase     = pNew;
        m_uiMaxSize = uiNewMax;
    }

protected:
    T*           m_pBase;      // +0x00
    unsigned int m_uiMaxSize;  // +0x04
    unsigned int m_uiSize;     // +0x08
    unsigned int m_uiGrowBy;   // +0x0C
};
