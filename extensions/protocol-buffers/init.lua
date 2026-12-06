-- Protocol Buffers support. The grammar library is native code, so Graphyne loads it only after
-- you allow the "native" permission on the Plugins page.
-- Grammar: tree-sitter-proto 0.2.0 (MIT, https://github.com/coder3101/tree-sitter-proto).

local libs = { windows = "protocol-buffers.dll", macos = "libprotocol-buffers.dylib", linux = "libprotocol-buffers.so" }

graphyne.languages.register({
  name = "Protocol Buffers",
  extensions = { "proto" },
  line_comment = "//",
  -- https://buf.build — `buf lsp serve`, used when buf is on PATH.
  lsp = { command = "buf", args = { "lsp", "serve" } },
  grammar = {
    library = libs[graphyne.os] or "libprotocol-buffers.so",
    symbol = "tree_sitter_proto",
    highlights = "highlights.scm",
  },
})
