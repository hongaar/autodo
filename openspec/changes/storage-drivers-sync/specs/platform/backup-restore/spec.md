## REMOVED Requirements

### Requirement: BAK-001 Repository configuration and setup
**Reason**: Cloud storage sync is the only backup and restore path (step 7c); restic and the backup target are removed. Replaced by STO-005, STO-006 (connecting cloud storage).

**Migration**: None (release-candidate state). Existing restic repositories are left untouched; connect cloud storage on the `Cloud storage` page.

### Requirement: BAK-002 Consistent snapshot and manifest
**Reason**: Cloud storage sync is the only backup and restore path (step 7c); restic and the backup target are removed. Replaced by STO-010 (generations and manifests).

**Migration**: None (release-candidate state). Existing restic repositories are left untouched; connect cloud storage on the `Cloud storage` page.

### Requirement: BAK-003 Backup contents
**Reason**: Cloud storage sync is the only backup and restore path (step 7c); restic and the backup target are removed. Replaced by STO-007 (what is kept in cloud storage).

**Migration**: None (release-candidate state). Existing restic repositories are left untouched; connect cloud storage on the `Cloud storage` page.

### Requirement: BAK-004 Retention
**Reason**: Cloud storage sync is the only backup and restore path (step 7c); restic and the backup target are removed. Replaced by STO-009: only the newest generation is kept, and older points in time are left to the cloud provider's version history.

**Migration**: None (release-candidate state). Existing restic repositories are left untouched; connect cloud storage on the `Cloud storage` page.

### Requirement: BAK-005 Verifying restored data
**Reason**: Cloud storage sync is the only backup and restore path (step 7c); restic and the backup target are removed. Replaced by STO-010 (verification).

**Migration**: None (release-candidate state). Existing restic repositories are left untouched; connect cloud storage on the `Cloud storage` page.

### Requirement: BAK-006 Restore drill
**Reason**: Cloud storage sync is the only backup and restore path (step 7c); restic and the backup target are removed. Replaced by STO-011 (drill from cloud storage).

**Migration**: None (release-candidate state). Existing restic repositories are left untouched; connect cloud storage on the `Cloud storage` page.

### Requirement: BAK-007 Staleness warnings
**Reason**: Cloud storage sync is the only backup and restore path (step 7c); restic and the backup target are removed. Replaced by STO-005.b and STO-012.

**Migration**: None (release-candidate state). Existing restic repositories are left untouched; connect cloud storage on the `Cloud storage` page.

### Requirement: BAK-008 Vault header copy next to the backups
**Reason**: Cloud storage sync is the only backup and restore path (step 7c); restic and the backup target are removed. Replaced by STO-007.c (the cloud `vault.json`).

**Migration**: None (release-candidate state). Existing restic repositories are left untouched; connect cloud storage on the `Cloud storage` page.

### Requirement: BAK-009 Restore from the setup wizard
**Reason**: Cloud storage sync is the only backup and restore path (step 7c); restic and the backup target are removed. Restore from cloud storage arrives with the next change of step 7c (`cloud-sharing-lease`); until then a lost instance cannot be restored.

**Migration**: None (release-candidate state). Existing restic repositories are left untouched; connect cloud storage on the `Cloud storage` page.
