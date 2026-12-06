-- CMake support. The grammar library is native code, so Graphyne loads it only after
-- you allow the "native" permission on the Plugins page.
-- Grammar: tree-sitter-cmake 0.7.6 (MIT, https://github.com/uyha/tree-sitter-cmake).

local libs = { windows = "cmake.dll", macos = "libcmake.dylib", linux = "libcmake.so" }

graphyne.languages.register({
  name = "CMake",
  extensions = { "cmake" },
  file_names = { "CMakeLists.txt" },
  line_comment = "#",
  -- https://github.com/regen100/cmake-language-server — used when it is on PATH.
  lsp = { command = "cmake-language-server" },
  grammar = {
    library = libs[graphyne.os] or "libcmake.so",
    symbol = "tree_sitter_cmake",
    highlights = "highlights.scm",
  },
})
