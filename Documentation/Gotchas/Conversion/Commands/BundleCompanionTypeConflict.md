# A bundle companion name can belong to a directory

A writer can stage a companion file whose name already belongs to an unrelated
directory. Before the type check, overwrite moved the directory into temporary
backup storage, published the staged file, and deleted the backup with the
directory contents after reporting success.

Choose an output directory with room for every companion. Current bundle
publication rejects file-to-directory and directory-to-file conflicts before
backing up existing outputs. Rollback restores a conflicting entry that
appeared during backup.

[Bundle overwrite behavior and evidence](../../../Changes/Commands/Publication/BundleOverwriteTypeGuard.md)
