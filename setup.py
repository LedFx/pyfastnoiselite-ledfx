import platform
import sysconfig

from Cython.Build import cythonize
from setuptools import Extension, setup

# Build against the stable ABI so one wheel per platform covers CPython 3.11+.
# 3.11 is the first version whose limited API has the buffer protocol that
# typed memoryviews need. Free-threaded builds have no stable ABI.
LIMITED_API = not sysconfig.get_config_var("Py_GIL_DISABLED")

# -g0 drops the debug info that CPython's default CFLAGS add: the wheel is
# about 4x smaller and the code is the same.
if platform.system() == "Windows":
    CXX_ARGS = []
elif platform.system() == "Darwin":
    CXX_ARGS = ["-std=c++11", "-stdlib=libc++", "-g0"]
else:
    CXX_ARGS = ["-std=c++11", "-g0"]

extension = Extension(
    "pyfastnoiselite.pyfastnoiselite",
    ["src/pyfastnoiselite/pyfastnoiselite.pyx"],
    include_dirs=["ext/FastNoise", "ext/CPPWrapper"],
    extra_compile_args=CXX_ARGS,
    extra_link_args=CXX_ARGS,
    language="c++",
    define_macros=[("Py_LIMITED_API", "0x030B0000")] if LIMITED_API else [],
    py_limited_api=LIMITED_API,
)

setup(
    ext_modules=cythonize(
        [extension],
        compiler_directives={
            "language_level": 3,
            "embedsignature": True,
            # An instance holds plain numbers and no buffers, and the tables of
            # FastNoiseLite are constant: settings changed while another thread
            # generates give odd noise, not a crash.
            "freethreading_compatible": True,
        },
    ),
    options={"bdist_wheel": {"py_limited_api": "cp311"}} if LIMITED_API else {},
)
