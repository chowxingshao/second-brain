---
created: 2026-12-09
tags: [flutter-bedrock, flutter, database]
---

# flutter-bedrock - Offline and Local Database

I keep one optional SQLite database (Drift) for data the app may show without a network. It is a read cache with a wipe on sign-out, not an offline-first sync engine. Items is the worked example: its list and detail screens show saved rows at once and refresh them in the background. This note covers where the database lives, how its schema changes, how cached reads behave, what happens to the rows when a session ends, and what to decide before keeping user data on a device.

Related: [[flutter-bedrock - Architecture]] · [[flutter-bedrock - Optional Capabilities]] · [[flutter-bedrock - Auth and Security]] · [[flutter-bedrock - Resilience and Connectivity]] · [[flutter-bedrock - Example Feature and Mocks]] · [[flutter-bedrock - Tooling and Generators]] · [[flutter-bedrock - Testing]] · [[flutter-bedrock - Errors Logging and Persistence]]

Last checked against source: 2026-12-09, commit `d2c2187`. Written from the code and the repo's docs. Nothing was built or run.

## Turning it on

`ENABLE_DATABASE` is the switch; its per-flavor defaults are in [[flutter-bedrock - Optional Capabilities#Flags]]. With the flag off, nothing is constructed, `appDatabaseProvider` returns `null` and every feature uses the network.

`bootstrap` calls `composeDatabase` before `composeAuth`. The order matters: a session restore that expires the session must already find the wipe hook registered. `composeDatabase` opens the database, registers it in GetIt (closed by `disposeDependencies`) and, with auth on, registers the session-end wipe hook. It returns `null` when the flag is off, or when a pending wipe from an earlier run failed (see [[#Session end]]). [Composition](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/app/composition/database_composition.dart) · [Providers](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/app/database/database_providers.dart) · [Bootstrap](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/bootstrap.dart)

## Where it lives and what is in it

`lib/app/database/app_database.dart` is the one `AppDatabase` class. It only lists tables and DAOs; a feature owns its tables and DAO under `lib/features/<name>/data/local/`. The file is `app_cache`, opened with `drift_flutter` in the app's documents directory. [AppDatabase](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/app/database/app_database.dart)

| Table | Owner | Holds |
| --- | --- | --- |
| `CacheEntries` | `lib/app/database/cache_entries.dart` | A generic key, JSON-string value and `updatedAt`, for a feature that does not need typed tables. Helpers: `putCache`, `readCache`, `deleteCache`, `clearCache` |
| `ItemRecords` | Items | One row per item fetched, with `cachedAt` for freshness and pruning |
| `ItemLists` | Items | One row per cached list query (its first page): `queryKey`, `total`, `cachedAt`. An empty result is cached too |
| `ItemListEntries` | Items | The order of items on a cached first page. Cascade foreign keys to both tables above; `PRAGMA foreign_keys = ON` runs in `beforeOpen` |

[Item tables](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/features/items/data/local/item_tables.dart) · [Items DAO](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/features/items/data/local/items_dao.dart) · [Cache entries](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/app/database/cache_entries.dart)

Two anchor comments in `app_database.dart` (`bedrock:anchor database-tables` and `database-daos`) plus one in the migration (`migration-steps`) are where the feature generator inserts its code. Keep them. [[#Generated cached and local features]] covers the generator.

## Migrations

The schema is version 2: version 1 was `CacheEntries` alone, and `from1To2` creates the three Items tables. A change to the schema ships three things together, or installed apps keep the old tables and fail on the first query that uses the new ones:

- a raised `schemaVersion` and a `fromNToN+1` step in `stepByStep`;
- a committed snapshot, `drift_schemas/app_database/drift_schema_v<N>.json`, plus the generated `app_database.steps.dart`;
- the generated migration tests under `test/drift/`.

The order for adding a table, as the repo's guide gives it:

1. Write the table and a `DatabaseAccessor<AppDatabase>` DAO in the feature, add both to `@DriftDatabase` and raise `schemaVersion`.
2. `dart run build_runner build --delete-conflicting-outputs`.
3. `dart run drift_dev make-migrations`, which writes the snapshot and the steps file.
4. Write the `fromNToN+1` step in `migration`.
5. Run build_runner and `make-migrations` again; the second `make-migrations` must report no changes.
6. Fill in the generated data-integrity test.
7. Commit the snapshot, the steps file and the tests.

Downgrades are not supported. To remove a shipped table, add a step that deletes it (`m.deleteTable(...)`), raise the version and regenerate; do not just delete the files.

Two tests guard this. `test/drift/app_database/migration_test.dart` loops over every snapshot version pair and runs `migrateAndValidate`. `test/drift/schema_version_test.dart` checks that the newest snapshot equals `schemaVersion`, so a bump without a snapshot fails. The repo states this as an architecture rule, "Schema changes ship a migration step and a snapshot", enforced by those two tests. `build.yaml` points `drift_dev` at the database, the `drift_schemas/` directory and `test/drift/`. [Schema rule](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/rules/architecture.md) · [Migration test](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/test/drift/app_database/migration_test.dart) · [Version test](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/test/drift/schema_version_test.dart) · [Snapshots](https://github.com/chowxingshao/flutter-bedrock/tree/d2c2187/drift_schemas/app_database) · [Steps file](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/app/database/app_database.steps.dart) · [build.yaml](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/build.yaml)

Host tests use `NativeDatabase.memory()`. Windows uses the built-in `winsqlite3.dll`; Linux needs `libsqlite3.so`, which CI installs when missing. More in [[flutter-bedrock - Testing]]. [Testing guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/testing.md)

## ReadCache and freshness

`ReadCache<T>` is the one piece of stale-while-revalidate logic. A feature's DAO implements `ReadCacheStore<T>` (read and save page 1 by query key, read, watch, save and delete a row, clear list orders) and `ReadCache` wraps a remote fetch around it. Rules it enforces:

- Only page 1 of each query is stored, and every fetched row. `ReadCache.keyOf` builds the query key from the URL parameters sorted by key, for example `q=lamp&status=active`.
- A response is written only if the session `generation` is unchanged since the request started. A request begun in an earlier session never fills the next one. With auth off the generation is a constant.
- A store error never fails the request. It is logged with a fixed message and the error type only, because SQLite errors carry statement parameters, which are cached content. The network answer is used.
- `get` stores a row on success and deletes it on a 404. `saved` (create, update) stores the row and forgets every cached page. `deleted` removes the row and forgets pages. Writes always go online first; create, edit and delete need a connection.

`FreshnessPolicy(maxAge, maxStale)` turns "when was this cached" into one of three states:

| State | Age | What a screen does |
| --- | --- | --- |
| `fresh` | under `maxAge` | Shows it, no request |
| `stale` | `maxAge` up to under `maxStale` | Shows it and fetches a newer copy in the background |
| `expired` | `maxStale` or older | Does not show it; loads from the network |

Items sets `maxAge` to 1 minute and `maxStale` to 7 days in `itemsFreshnessProvider`. A generated `--cached` feature starts with the same two values.

Two small types carry the result to the UI. `CachedPage<T>` is a first page with `items`, `total` and `cachedAt`. `Cached<T>` wraps one value with `cachedAt` (null when it came straight from the network) and `revalidateError` (why the refresh failed while the cached value is still shown). [ReadCache](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/storage/read_cache.dart) · [FreshnessPolicy](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/storage/freshness.dart) · [Cached types](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/storage/cached.dart) · [Items controller](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/features/items/presentation/controllers/items_controller.dart)

## How Items uses it

`itemsRepositoryProvider` returns the plain `ItemRepositoryImpl` when `appDatabaseProvider` is `null`, and a `CachedItemRepository` over it otherwise. The DAO prunes while saving a first page: at most 20 cached queries (`maxQueries`, the oldest dropped), and item rows older than 7 days (`keepFor`) that no cached list uses.

- **List.** `ItemsController` overrides `PagedListController.readCachedFirstPage` and `freshnessOf`. A cached page 1 that is not expired is shown at once; if it is stale, a background refresh follows. A failed pull-to-refresh or banner Retry keeps the saved rows and the banner instead of replacing them with an error. Loading more on a stale cached page appends live later pages to the cached page 1, so the list can mix the two until page 1 refreshes.
- **Detail.** `itemProvider` is a `StreamProvider`. `ItemsDao.watchRow` feeds `CachedItemRepository.watch`, so the screen updates when the fetch writes the row. A failed fetch with no usable row emits one error and ends the stream. A 404 deletes the row.
- **Writes** stay online and, on success, update the row and forget cached pages.

[Cached repository](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/features/items/data/cached_item_repository.dart) · [Paged list controller](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/state/paged_list_controller.dart) · [Item detail screen](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/features/items/presentation/screens/item_detail_screen.dart) · [Items screen](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/features/items/presentation/screens/items_screen.dart)

## The saved-data banner

`AppSavedDataBanner` shows "Showing saved data from {time}" with a Retry button above data read from the local database, but only while it cannot be refreshed: the background fetch failed (`revalidateError` set) or the device is offline. It shows nothing for network data or for cached data that refreshed. The time is a clock time for today and a short date plus time for earlier days. It is separate from the offline strip that every `AppScaffold` shows; that one is in [[flutter-bedrock - Resilience and Connectivity#Offline banner]]. The Items list and detail screens use it, and it is a shared widget so a generated `--cached` feature can too. [Banner](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/shared/widgets/feedback/app_saved_data_banner.dart) · [Catalog story](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/catalog/stories/feedback/app_saved_data_banner_story.dart)

## Session end

With auth on, every session end (sign-out or expiry) wipes the database. `composeDatabase` registers a session-end hook, and the hook order is the one described in [[flutter-bedrock - Auth and Security#Session-end hooks]]: memory cleared and the generation bumped, then hooks, then the stored tokens deleted, then listeners. The wipe runs in that second step, before the tokens go.

The wipe itself, in order:

1. Set the preference flag `flutter_bedrock.database_wipe_pending` (`PrefKeys.databaseWipePending`).
2. `AppDatabase.wipeUserData()` deletes every row of every table in one transaction, children before parents. `AppDatabase.keptOnWipe` is an empty set; a table named there is skipped, and it is the opt-out for a table that holds no user data.
3. Remove the flag.

Interrupted wipe recovery follows from that order. An app killed between the wipe and the token delete still has the token and the flag at the next launch. At startup `composeDatabase` sees the flag and finishes the wipe before anything can read the data. If that startup wipe fails, it logs the failure, closes the database and returns `null`: that launch runs without a database and the flag stays for the next launch. A hook failure during a normal sign-out is logged ("retried at next launch") and never blocks the sign-out.

With auth off, no hook is registered and nothing is wiped. In memory, providers may still hold the previous account's rows after a session ends, until they are disposed or invalidated. List providers stay alive about 30 seconds when unwatched (`cacheFor`), so an app whose lists are visible while signed out should invalidate them on session end. [Session manager](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/session/session_manager.dart) · [Cache-for helper](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/state/cache_for.dart)

## Generated cached and local features

`dart run tool/generate.dart feature <plural> <singular> --cached` makes a feature that caches like Items, through `ReadCache`. `--local` makes a device-only CRUD feature with no remote. The two cannot be combined and both need the database flag on. Both edit `app_database.dart` at the anchors, raise `schemaVersion`, write the migration step and run the build and `make-migrations` commands for you. Local rows are wiped at session end like every table; a `--local` feature shows a not-available state when the flag is off. The file lists, the commands, the failure handling and the removal procedure are in [[flutter-bedrock - Tooling and Generators]]. [Generators guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/generators.md) · [Generator code](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/tool/generator/database.dart)

## Before keeping user data on a device

**Backups.** Android Auto Backup and iOS backups include the app's documents directory, where `app_cache` lives. Tokens in the Keystore and Keychain are not restored with it, so a restored device can start signed out with the old account's cached rows. The template does not exclude the database from backup. If the cached data is sensitive: on Android, exclude the file in `dataExtractionRules` (Android 12+) and `fullBackupContent` (older); on iOS, set the file's `isExcludedFromBackup` resource value. Both are native changes and a product owner's decision.

**Encryption at rest is documented, not built.** The database file is plaintext. When the threat model needs it (regulated data, shared devices), the repo's guide sketches the route: swap `sqlite3_flutter_libs` for `sqlcipher_flutter_libs` (they conflict; a build-time change that adds a few MB per ABI), generate a random key per install and keep it in `SecureStorage`, open with `PRAGMA key` in the executor's `setup`, and move an existing plaintext file with `sqlcipher_export` once. Nothing of this is in the template. Either way, do not cache secrets (tokens, passwords, payment data) in tables.

Runtime capability flags do not remove plugin dependencies or native binaries; removing SQLite from a product means following the repo's optional-capabilities guide (flag defaults are in [[flutter-bedrock - Optional Capabilities#Flags]]). [Local persistence guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/local-persistence.md) · [Optional capabilities guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/optional-capabilities.md)
