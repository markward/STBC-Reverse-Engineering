cmake_minimum_required(VERSION 3.20)
project(Utopia CXX)

# ---------------------------------------------------------------------------
# MSVC 6.0 SP5/SP6 flags recovered from the binary. DO NOT CHANGE CASUALLY.
# Each of these is a project-killer if wrong (see the design spec §2.2).
#
#   /MT   static CRT      — no MSVCRT.dll import; HeapAlloc/RtlUnwind/TlsAlloc.
#                           (_malloc anchored at 0x0085B028.)
#   /O2   optimize        — implies /Ob2 /Oi /Og; matches observed inlining.
#   /GR-  RTTI OFF        — only 21 type descriptors exist, all CRT/STL.
#                           Vtables therefore have NO -4 Complete Object Locator.
#                           Building with /GR shifts EVERY vtable by 4 bytes and
#                           nothing in the game matches. (Verified in Phase 0:
#                           slot 0 of every vtable is a real .text function.)
#   (no /GF)              — string literals live in writable .data, per-obj
#                           contiguous. This is what made link-order analysis
#                           possible; turning /GF on also changes codegen.
#
# /GX (exceptions) is PER-TRANSLATION-UNIT and must be verified per file. The NI
# libs may have been built /GX- while game code was /GX. Prolog bytes differ.
# ---------------------------------------------------------------------------
set(CMAKE_CXX_FLAGS_RELEASE "/MT /O2 /GR-")

add_library(utopia STATIC
    # The grind fills this in. Empty is correct for Phase 0.
)

target_include_directories(utopia PRIVATE
    ${CMAKE_CURRENT_SOURCE_DIR}/include
    ${CMAKE_CURRENT_SOURCE_DIR}/include/generated
)
