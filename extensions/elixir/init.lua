-- Elixir support. The grammar library is native code, so Graphyne loads it only after
-- you allow the "native" permission on the Plugins page.
-- Grammar: tree-sitter-elixir 0.3.5 (Apache-2.0, https://github.com/elixir-lang/tree-sitter-elixir).

local libs = { windows = "elixir.dll", macos = "libelixir.dylib", linux = "libelixir.so" }

graphyne.languages.register({
  name = "Elixir",
  extensions = { "ex", "exs" },
  file_names = { "mix.lock" },
  line_comment = "#",
  -- https://github.com/elixir-lsp/elixir-ls — used when elixir-ls is on PATH.
  lsp = { command = "elixir-ls" },
  -- {file}, {dir} and {name} are filled in by Run (Shift+F10).
  run = "elixir {file}",
  grammar = {
    library = libs[graphyne.os] or "libelixir.so",
    symbol = "tree_sitter_elixir",
    highlights = "highlights.scm",
  },
})
