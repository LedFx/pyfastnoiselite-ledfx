#pragma once

#include <Python.h>

#include "Cpp/FastNoiseLite.h"

// Guards one instance on free-threaded Python. On ordinary Python the GIL does
// that, and this is empty.
class InstanceLock {
public:
#ifdef Py_GIL_DISABLED
    void lock() { PyMutex_Lock(&mutex); }
    void unlock() { PyMutex_Unlock(&mutex); }

private:
    PyMutex mutex = {0};
#else
    void lock() {}
    void unlock() {}
#endif
};

class FastNoiseLitePy : public FastNoiseLite {
public:
    FastNoiseLitePy() : FastNoiseLite() {}
    void SetNoiseTypePy(int t) { SetNoiseType(static_cast<NoiseType>(t)); }
    void SetRotationType3DPy(int t) { SetRotationType3D(static_cast<RotationType3D>(t)); }
    void SetFractalTypePy(int t) { SetFractalType(static_cast<FractalType>(t)); }
    void SetCellularDistanceFunctionPy(int t) { SetCellularDistanceFunction(static_cast<CellularDistanceFunction>(t)); }
    void SetCellularReturnTypePy(int t) { SetCellularReturnType(static_cast<CellularReturnType>(t)); }
    void SetDomainWarpTypePy(int t) { SetDomainWarpType(static_cast<DomainWarpType>(t)); }

};
