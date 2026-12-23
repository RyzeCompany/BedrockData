# Publishing BedrockData for RyzeMP

Composer package: `ryzemcbe/bedrock-data` (library). Source: https://github.com/RyzeCompany/BedrockData.

Versioned Bedrock network data consumed by RyzeMP; existing asset paths and formats are preserved.

## Public package release checklist

1. Verify the exact revision against the matching RyzeMP core and the other Bedrock dependency.
2. Make this repository public after reviewing its contents and license; a private repository cannot be submitted to public Packagist.org as an installable source package.
3. Create a tested SemVer prerelease tag on `main`, for example `v1.0.0-beta.3` **only if** that version has actually been tested and designated.
4. Submit this repository URL on https://packagist.org/packages/submit and enable its GitHub update hook.
5. Confirm the tagged version resolves and can be downloaded via Composer without special repository configuration.

Once the corresponding release is available on Packagist, developers can install it with:

```bash
composer require ryzemcbe/bedrock-data:<released-version>
```

Do not publish or recommend `dev-main` as a stable API contract. Tags, package registration, and an end-to-end RyzeMP CI build are required for release readiness.

## Bedrock 1.26.70 preview (2259)

Test both branches together in a separate Composer project with access to both repositories.

```sh
composer init --name=ryze/preview --no-interaction
composer config repositories.ryzedata vcs https://github.com/RyzeCompany/BedrockData.git
composer config repositories.ryzeprotocol vcs https://github.com/RyzeCompany/BedrockProtocol.git
composer require 'ryzemcbe/bedrock-data:dev-feature/bedrock-1.26.70' 'ryzemcbe/bedrock-protocol:dev-feature/bedrock-1.26.70'
```

Keep the consumer lockfile for reproducible builds. Before tagging, test login, spawn, inventory and chunk delivery with both 2225 and 2259 on a core that selects the matching data.

Data source is [EndstoneMC/bedrock-data](https://github.com/EndstoneMC/bedrock-data/tree/7106cbdd3cd937f343520f03234d01b117311a91) for BDS 1.26.70.3. From this repository root run `python3 tools/build-12670.py /path/to/bedrock-data --check` with Python 3.10+ and nbtlib 2.0.4 (pip install nbtlib==2.0.4) and that checkout, or `sha256sum -c tools/SHA256SUMS-12670` offline. Omit `--check` to regenerate.

The legacy metadata map uses 1.26.60 equivalents, projecting out locked and bottom for repeaters and scaffolding. New blocks use matching state families, ice age or zero for stateless blocks. Validate these derived mappings in game. Voxel shapes and Jigsaw are source JSON. The latter requires conversion before use by a network NBT loader. Item component NBT is generated from the SNBT in the pinned items.json. The preview does not export new recipe NBT.
