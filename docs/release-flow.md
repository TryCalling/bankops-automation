# Release Flow

## Release stages

- `draft`: metadata created but not yet promoted
- `pending_approval`: waiting for stage sign-off
- `approved`: stage approved and ready for promotion
- `promoted`: stage manifest rendered and promoted
- `released`: production completed

## Example flow

1. Create release from YAML manifest.
2. Promote to `sit`.
3. Approve `uat` and promote to `uat`.
4. Approve `prod` and promote to `prod`.
5. Use generated rollback plan if release health degrades.
