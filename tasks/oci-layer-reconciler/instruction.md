# Repair the OCI layer reconciler

`/app/reconcile.py` is a buggy offline reconciler for normalized OCI image layers. Repair it and create `/app/output/sample.json` for `/app/sample.json`.

Run it as `python3 /app/reconcile.py INPUT.json OUTPUT.json`.

The input is `{"layers":[LAYER,...]}`. A layer is an array of entries, processed in order. Each entry has a relative POSIX `path` and an `op`:

- `dir`: create or replace a directory, with integer `mode`.
- `file`: create or replace a regular file, with integer `mode` and UTF-8 string `data`.
- `symlink`: create or replace a symbolic link, with integer `mode` and string `target`. Targets are recorded literally and never followed.
- `hardlink`: create or replace an entry referring to the same regular-file inode as the current `target` path. The target must currently be a regular file and may name a hardlink.
- `whiteout`: remove `path` and its entire subtree if present.
- `opaque`: `path` must currently be a directory. Remove descendants inherited from earlier layers, but retain descendants created earlier in the current layer. The directory itself remains.
- `copytree`: `source` must name a current directory and `path` is the destination. Snapshot the source subtree before changing the destination, then replace the destination subtree with the snapshot. This works when source and destination overlap. Copied directories and symlinks retain metadata. Copied regular files receive new inodes, while hardlink relationships wholly inside the copied subtree remain hardlinks to one another. They never remain linked to the source. Copied entries belong to the current layer for later `opaque` operations.

Paths are lexical. Inputs use nonempty relative paths with no empty, `.` or `..` component and no NUL. A non-directory operation replaces an existing directory and its subtree. Creating an entry automatically creates missing parent directories with mode `493` (`0755`); if a parent is a file or link, that parent is replaced by such a directory. Recreating an existing directory changes its mode without removing children. Replacing or deleting one hardlink does not affect its siblings. A new `file` always creates a new inode.

Write a JSON array describing the final non-root entries, sorted by path using Unicode code-point order. Every row contains `path`, `kind`, and `mode`. Symlinks also contain literal `target`. File rows contain lowercase `sha256` of the UTF-8 bytes and byte `size`. If a regular-file inode has two or more surviving names, every row for it also contains `link_group`, equal to the lexicographically smallest surviving path for that inode. Do not emit `link_group` for a single surviving name.

Every directory row also contains `tree_sha256`. Compute directory hashes bottom-up after the complete namespace and all `link_group` values are known. For each immediate child in child-name order, form a compact JSON array using UTF-8 with `ensure_ascii=false`: `[name,kind,mode,payload]`. `payload` is the child's `tree_sha256` for a directory, its literal target for a symlink, or `[sha256,size,link_group_or_null]` for a file. Join those compact JSON arrays with a single newline byte, with no trailing newline, and SHA-256 that byte string. The empty directory hashes the empty byte string. The implicit root is not emitted.

The limits are 80 layers, 120,000 entries, path length 300, data length 2,000, and final path depth 80. The worker is limited to 64 MiB and 20 seconds per input. You may edit only `reconcile.py`, with at most 260 added plus removed lines relative to `/tests/original.py.txt`. Python standard library only.
