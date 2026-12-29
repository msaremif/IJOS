# IJOS Agent tests

Tests of the IJOS Agent and its mandatory Warm-up (`../SPECIFICATION.md`). Standard
library `unittest` only; no test dependency.

## Run

From the repository root:

```bash
python3 -m unittest discover -s Agents/ijos-agent/tests -t Agents/ijos-agent
```

One module, or the tests whose name matches a word:

```bash
python3 -m unittest discover -s Agents/ijos-agent/tests -t Agents/ijos-agent -p 'test_binding.py'
python3 -m unittest discover -s Agents/ijos-agent/tests -t Agents/ijos-agent -k fingerprint
```

Lint and types, from `Agents/ijos-agent/`:

```bash
uvx ruff check . && uvx ruff format --check . && uvx pyright
```

Requirements: Python 3.12 or later, and `git`. The full suite takes about five minutes in
one process, more on a slow disk: almost every test drives the launcher as a session would, one process per
command. The test classes do not depend on each other and can run at the same time.

## What is synthetic

Everything. No test reads a real project, and no test writes into this repository
or into the home directory. The only file a run can leave here is
Python's own cache of `tests/__init__.py`, which git ignores; `python3 -B` avoids it.

- `support.py` builds a synthetic IJOS repository in a temporary directory: a first
  commit that stands for the 0.4 state (it is the root commit and the legacy commit),
  and a second commit that stands for the current state, with the Dossier Product
  Profile, the Lite Research Product Profile, the Corpus Report
  Profile, a synthetic `manifest.json` (the real
  schema, small `min_lines`, the synthetic commits) and a copy of the real
  `ijos_warmup/`, `skill/` and both `install.py`. The two commits are built once per test
  process. Every test gets its own copy of that repository, with the registration the
  installer would write.
- The synthetic repository declares version 0.5.0 in its second commit. Its versions are
  invented and say nothing about the real ones. `PreviousVersionRunTests` takes a copy
  through a release that adds products: a commit that holds only the dossier profile, then
  a commit that declares 0.5.1, adds the LITE and CORPUS products with their profiles and
  names the earlier commit in `legacy_versions`.
- The release source of every synthetic repository is a bare repository beside it
  (`releases.git`), where `Sandbox.commit` publishes the current state as the release of the
  version it declares. No test contacts GitHub.
- `test_synchronization.py` works on an installation cloned from that source, through its
  entry point. `git` is a wrapper there: it logs each call, and can act out one failure of
  the network, the sign-in, a download or a checkout.
- `test_installer.py` runs the installer with an empty home and a `PATH` that holds only
  the platform commands the test puts there, as files that do nothing. No platform is
  started.
- The synthetic canon is numbered placeholder sentences. It restates no rule of
  `Methodology/` or `Docs/ijos-process.md`; it only carries the structure the Warm-up
  parses (the Skills table, the checkpoint table, identity headers, references).
- Projects, subjects and decisions are placeholders: Subject A, Company One,
  `IJOS-Topic-One`, `D-001`.
- Every command runs with a minimal environment (`PATH`, an empty `HOME`, a private
  `TMPDIR`) and with a working directory that is neither the repository nor the
  project. Snapshots and blocked records therefore land in the test's own directory.
- Expected hashes are recomputed from the specification, not taken from the
  controller: `support.spec_fingerprint` (SPECIFICATION 4.4), `support.spec_normalize`
  (4.5) and `support.spec_integrity` (the integrity hash of the state file).
- `audit_driver.py` runs the launcher under a Python audit hook and logs the files
  it opens, the directories it lists, the processes it starts and any network event.
- `test_real_repository.py` is the only module that looks at the real repository, and
  it only reads: git runs without optional locks, and the launcher and the conformance
  suite write no cache.

## Required behaviors and their tests

Every blocked scenario in every module goes through `assert_blocked` (`support.py`),
which asserts row 10: exit code 2, `IJOS-WARMUP STATUS: BLOCKED`, the stop directive,
and no `AUTHORIZED` anywhere in the output.

| # | Behavior | Module | Tests |
| --- | --- | --- | --- |
| 1 | Successful invocation; evidence in the workspace | `test_invocation.py` | `SuccessfulInvocationTests` (`test_warmup_then_attest_authorizes_a_new_article_run`, `test_evidence_files_exist_in_the_workspace_and_nowhere_else`, `test_state_file_follows_the_documented_structure`, `test_state_file_integrity_is_the_hash_of_its_canonical_json`, `test_history_is_append_only_and_every_cycle_keeps_its_record`), `NextActionTests` (`test_printed_attest_and_gate_commands_run_as_printed`, `test_json_output_is_one_object_with_the_same_keys_for_every_command`) |
| 2 | Valid repository and Skill discovery | `test_invocation.py`, `test_repository.py` | `SkillDiscoveryTests` (`test_record_lists_the_three_skills_with_paths_and_hashes_of_the_canonical_table`, `test_report_names_every_skill_with_number_name_path_and_hash`, `test_selfcheck_verifies_repository_version_skills_and_dependencies_only`), `test_registered_canonical_repository_is_verified` |
| 3 | Invalid repository | `test_repository.py` | `test_directory_that_is_not_a_git_repository_is_blocked`, `test_repository_with_another_root_commit_is_blocked`, `test_manifest_naming_another_root_commit_is_blocked`, `test_repository_without_a_registration_is_blocked`, `test_clone_at_another_path_has_no_registration_and_is_blocked`, `test_copied_repository_carries_a_registration_for_another_path_and_is_blocked`, `test_registration_naming_another_path_is_blocked`, `test_altered_manifest_identity_is_blocked`, `test_copy_nested_in_another_working_tree_is_blocked` |
| 4 | Missing, truncated or unidentified Skill; Skills table; unknown file | `test_methodology.py` | `SkillTests` (`test_missing_discovery_skill_is_blocked`, `test_missing_synthesis_skill_is_blocked`, `test_missing_writing_skill_is_blocked`, `test_truncated_skill_is_blocked`, `test_skill_without_its_identity_header_is_blocked`, `test_skills_table_disagreeing_with_the_manifest_is_blocked`, `test_unknown_file_in_the_methodology_directory_is_blocked`) |
| 5 | Incompatible versions | `test_methodology.py` | `VersionTests` (`test_disagreeing_version_sources_are_blocked`, `test_version_source_without_a_declaration_is_blocked`, `test_version_above_the_supported_range_is_blocked`, `test_version_below_the_supported_range_is_blocked`, `test_two_part_version_equals_its_three_part_form`, `test_uncommitted_change_to_a_governing_or_methodology_file_blocks_a_new_run`) |
| 6 | Missing dependency | `test_methodology.py` | `DependencyTests` (`test_missing_template_is_blocked`, `test_missing_knowledge_file_is_blocked`, `test_missing_referenced_path_is_blocked`, `test_missing_reference_under_another_prefix_is_advisory`, `test_failing_conformance_suite_is_blocked`, `test_missing_profile_blocks_dossier_but_not_article`, `test_selfcheck_treats_the_profile_as_mandatory`, `test_missing_lite_profile_blocks_lite_and_uncertain_only`, `test_missing_dossier_profile_does_not_block_lite`, `test_selfcheck_treats_the_lite_profile_as_mandatory`), `GoverningTests` |
| 7 | Unavailable project path; project inside the repository; project that is a file | `test_project.py` | `ProjectPathTests` (`test_unavailable_project_path_is_blocked`, `test_project_that_is_a_file_is_blocked`, `test_project_inside_the_repository_is_blocked`, `test_project_that_is_the_repository_or_contains_it_is_blocked`, `test_project_reached_through_a_link_into_the_repository_is_blocked`, `test_no_folder_inside_the_repository_is_accepted_as_a_project`), `WorkspaceTests` |
| 8 | Source folders | `test_project.py` | `SourceFolderTests` (`test_missing_required_source_folder_is_blocked`, `test_present_source_folder_is_reported_with_its_entry_count_and_no_file_names`, `test_conventional_source_folder_is_detected_case_insensitively`, `test_project_without_any_source_folder_is_not_a_failure`) |
| 9 | Correct Warm-up report; no subject material | `test_invocation.py` | `WarmupReportTests` (`test_record_holds_every_field_of_the_evidence_specification`, `test_mandatory_flags_of_the_checks_follow_the_specification`, `test_report_shows_status_version_revision_fingerprint_skills_project_and_checks`, `test_report_file_holds_the_same_content_in_markdown`, `test_source_file_names_and_bodies_never_reach_the_record_or_the_report`, `test_controller_has_no_parameter_for_a_subject_or_an_instruction`) |
| 10 | Fail-closed behavior | `test_fail_closed.py`, `support.py` | `assert_blocked`; `BlockedScenarioTests` (`test_every_repository_defect_blocks_warmup_and_selfcheck`, `test_every_project_defect_blocks_warmup`), `AfterABlockedWarmupTests` (`test_attest_gate_and_status_refuse_when_the_block_left_no_workspace`, `test_attest_gate_and_status_refuse_when_the_block_is_recorded_in_the_workspace`), `UnexpectedErrorTests` |
| 11 | Methodology fingerprint | `test_fingerprint.py` | `test_fingerprint_follows_the_specified_formula`, `test_fingerprint_changes_when_any_effective_file_changes_by_one_byte`, `test_fingerprint_ignores_files_outside_the_effective_set`, `test_fingerprint_differs_between_article_and_dossier`, `test_fingerprint_differs_between_the_products`, `test_article_fingerprint_ignores_the_profile_and_dossier_does_not`, `test_lite_profile_changes_the_lite_fingerprint_only`, `test_corpus_profile_changes_the_corpus_fingerprint_only`, `test_fingerprint_is_not_tied_to_a_commit` |
| 12 | Stale authorization | `test_binding.py` | `StaleAuthorizationTests` (`test_committed_skill_change_continues_under_the_binding_from_a_snapshot`, `test_gate_after_a_change_directs_reads_to_the_bound_content`, `test_uncommitted_skill_change_behaves_the_same_way`, `test_resume_after_a_change_reads_the_bound_methodology_from_a_snapshot`, `test_snapshot_file_changed_between_challenge_and_attestation_fails`, `test_missing_bound_commit_is_blocked`, `test_bound_files_that_do_not_match_the_bound_commit_are_blocked`) |
| 13 | Resume without silent migration | `test_binding.py` | `ResumeWithoutSilentMigrationTests` (`test_run_without_a_recorded_version_binds_to_the_legacy_commit`, `test_legacy_run_reads_the_legacy_skill`, `test_run_recorded_at_an_unknown_version_is_blocked`, `test_run_recorded_at_the_current_version_gets_a_first_binding`, `test_rebind_without_an_active_decision_is_refused`, `test_rebind_with_an_active_decision_switches_and_requires_attestation_again`, `test_gate_fails_when_run_state_disagrees_with_the_binding`) |
| 14 | ARTICLE invocation | `test_invocation.py` | `ArticleInvocationTests` (`test_article_reads_exclude_the_profile`, `test_article_effective_set_and_fingerprint_exclude_the_profile`, `test_article_gates_never_ask_for_the_profile`) |
| 15 | DOSSIER invocation | `test_invocation.py` | `DossierInvocationTests` (`test_dossier_requires_the_profile_to_be_read_before_authorization`, `test_uncertain_requires_every_profile`, `test_depth_without_dossier_is_a_usage_error`, `test_new_run_without_a_declared_product_stays_pending`) |
| 16 | Three checkpoints preserved | `test_checkpoints.py` | `CheckpointTableTests` (`test_process_document_with_a_fourth_checkpoint_column_is_blocked` and five more table defects), `GatesAreNotCheckpointsTests` (`test_gate_returns_at_once_while_standard_input_stays_open`, `test_warmup_and_gates_authorize_without_any_owner_step`), `StaticCheckpointTests` (`test_controller_never_waits_for_typed_input`, `test_agent_documents_define_no_further_checkpoint`, `test_skill_protocol_keeps_exactly_three_checkpoints`) |
| 17 | No generic-research fallback | `test_fail_closed.py` | `NoGenericResearchFallbackTests` (`test_blocked_output_ends_with_the_stop_directive_and_the_remediation`, `test_skill_protocol_carries_the_fail_closed_rule`, `test_no_option_skips_a_check_or_forces_an_authorization`), `AfterABlockedWarmupTests` (`test_blocked_warmup_cancels_an_earlier_authorization`, `test_identity_failure_between_warmup_and_attest_blocks_the_cycle`, `test_identity_failure_after_authorization_blocks_gate_and_status`), `test_authorization_that_cannot_be_recorded_is_not_reported` |
| 18 | No dependency on conversational memory | `test_attestation.py` | `NewCycleTests` (`test_new_cycle_clears_attestation_and_issues_a_new_challenge`, `test_gate_from_a_different_session_is_blocked`), `AnswerCheckingTests` (`test_wrong_line_fails_and_draws_a_new_challenge_for_that_file`, `test_file_changed_after_the_challenge_fails`, `test_three_failed_attestations_block_the_cycle`), `ChallengeShapeTests`, `EditedStateTests` (`test_edited_state_file_is_rejected`) |
| 19 | No dependency on another repository | `test_isolation.py` | `IndependenceTests` (`test_whole_flow_passes_with_an_empty_home_and_a_foreign_working_directory`, `test_run_leaves_the_repository_untouched`, `test_git_environment_variables_cannot_point_the_controller_elsewhere`), `AuditedFlowTests` (reads, directory listings, processes, network), `StaticIndependenceTests` (`test_only_standard_library_modules_are_imported`, `test_no_network_module_is_imported`, `test_code_and_config_name_no_location_outside_the_repository`, `test_code_and_config_name_one_repository_and_one_environment`) |
| 20 | Launcher | `test_launcher_installer.py` | `LauncherTests` (`test_launcher_works_through_a_symlinked_skill_directory_from_another_directory`, `test_copied_skill_directory_fails_closed`, `test_old_python_fails_closed`), `SkillProtocolTests` (`test_every_command_of_the_skill_protocol_runs_as_written`) |
| 21 | Stage gates | `test_gates.py` | `test_gate_for_the_next_stage_requires_its_skill_when_it_was_not_attested`, `test_gate_for_a_stage_of_an_attested_skill_authorizes_at_once`, `test_every_stage_of_the_pipeline_asks_for_its_skill_once`, `test_gate_without_any_warmup_is_blocked`, `test_gate_before_the_attestation_is_blocked`, `test_gate_after_a_blocked_warmup_is_blocked`, `test_gate_requires_the_governing_file_again_when_it_changed` |
| 22 | Real repository, read-only | `test_real_repository.py` | `ManifestAgreesWithCanonTests` (Skills table, stage vocabulary, version sources, root commit, the compatibility commits and the profiles each holds, the products and their profiles), `NativeIntegrationTests` (`test_skill_file_has_valid_frontmatter_and_fits_the_size_limit`, `test_no_banned_case_term_appears_under_agents`), `RealSelfcheckTests` |
| 23 | LITE invocation | `test_invocation.py`, `test_gates.py` | `LiteInvocationTests` (`test_lite_requires_the_lite_profile_to_be_read_before_authorization`, `test_lite_profile_challenge_cannot_be_skipped_with_a_wrong_answer`, `test_depth_with_lite_is_a_usage_error`, `test_lite_gates_ask_for_the_stage_skill_and_never_for_the_dossier_profile`, `test_resumed_lite_run_reads_the_lite_profile_from_the_start`, `test_article_and_dossier_runs_never_read_the_lite_profile`), `test_gate_that_resolves_an_article_into_a_lite_run_requires_the_lite_profile`, `test_gate_resolves_an_uncertain_product_into_a_lite_run`, `test_gate_with_a_depth_for_a_lite_run_is_a_usage_error` |
| 24 | A run recorded before a product profile existed keeps its version | `test_binding.py` | `PreviousVersionRunTests` (`test_previous_state_knows_no_lite_product`, `test_new_run_after_the_upgrade_is_bound_to_the_next_version`, `test_run_recorded_under_the_previous_version_is_bound_to_its_commit`, `test_run_recorded_under_the_previous_version_cannot_become_a_lite_run`, `test_run_recorded_under_the_previous_version_cannot_become_a_corpus_run`, `test_run_bound_before_the_upgrade_continues_from_its_snapshot`, `test_undecided_run_bound_before_the_upgrade_needs_its_product_decided`, `test_owner_decision_switches_a_previous_version_run_to_the_next_version`) |
| 25 | CORPUS invocation | `test_invocation.py`, `test_gates.py`, `test_methodology.py` | `CorpusInvocationTests` (`test_corpus_requires_its_profile_to_be_read_before_authorization`, `test_depth_with_corpus_is_a_usage_error`, `test_resumed_corpus_run_reads_its_profile_from_the_start`, `test_other_products_never_read_the_corpus_profile`), `test_gate_resolves_an_uncertain_product_into_a_corpus_run`, `test_gate_with_a_depth_for_a_corpus_run_is_a_usage_error`, `test_missing_corpus_profile_blocks_corpus_and_uncertain_only` |
| 26 | No product changes the tools of the session, CORPUS included | `test_invocation.py` | `SessionToolsTests` (`test_the_skill_registers_no_hook_and_names_no_tool_restriction`, `test_the_controller_has_no_command_that_decides_on_tool_calls`, `test_a_corpus_run_is_authorized_in_the_same_words_as_any_other`) |
| 27 | A retired product type is recognized and never translated | `test_invocation.py`, `test_researcher_and_history.py` | `RetiredProductTests`, `test_a_retired_product_is_recognized_through_the_link` |
| 28 | Installation on every platform; conflicts, prerequisites, paths with spaces and non-Latin letters; removal | `test_installer.py` | `InstallTests`, `CheckAndRemovalTests` |
| 29 | Release-pinned update that undoes itself; a run in progress keeps its version | `test_installer.py` | `UpdateTests` |
| 30 | Researcher configuration: optional, private, never quoted, never overwritten | `test_researcher_and_history.py` | `ResearcherConfigurationTests` |
| 31 | The session is taken from the platform | `test_researcher_and_history.py` | `SessionTests` |
| 32 | Runs recorded before this history began | `test_researcher_and_history.py` | `HistoryLinkTests` |
| 33 | A new investigation asks for the newest approved release: none newer; a newer one; versions as numbers; a tag outside `main`, a pre-release and an untagged commit are never selected | `test_synchronization.py` | `NewestReleaseTests` |
| 34 | A release is installed only after it was verified: its own checks, version, source, history | `test_synchronization.py` | `VerificationTests` |
| 35 | GitHub cannot be reached, refuses the sign-in or the access, or does not answer; a failed download; a failed and an interrupted installation: the last verified release stays, and the output says so | `test_synchronization.py` | `FailureTests`, `SlowSourceTests` |
| 36 | A changed installation or a local commit blocks a new investigation; nothing is overwritten | `test_synchronization.py` | `LocalChangeTests` |
| 37 | A new run is bound to the installed release; an existing run keeps its version and asks nobody | `test_synchronization.py` | `BindingTests`, `RecordTests` |
| 38 | No run uses parts of two releases: the session's protocol, the lock, Warm-ups at the same time | `test_synchronization.py` | `OneReleaseTests` |
| 39 | Independence from the researcher configuration and other installations; no research data sent; nothing pushed | `test_synchronization.py` | `IndependenceTests` |
| 40 | The manual commands beside the automatic update | `test_synchronization.py` | `ManualCommandTests` |

## Notes for maintainers

- `test_real_repository.py` needs a git clone. Where the clone is not registered, the
  real `selfcheck` is expected to be `BLOCKED` with R4. While `AGENTS.md` or a methodology file has
  uncommitted changes, the real `selfcheck` is expected to be `BLOCKED` with V3 only.
- `test_synthetic_manifest_has_the_schema_and_the_values_of_the_real_manifest` fails
  when `manifest.json` changes: update `support.synthetic_manifest` with it.
- `test_old_python_fails_closed` is skipped on a machine without an interpreter older
  than Python 3.12. The permission and letter-case tests skip where they cannot apply.
- A test that needs a defect creates it in its own synthetic repository; never weaken
  an assertion to make a test pass.

## Not covered by automated tests

- GitHub itself: its real answers, and a download from it. After a release is published,
  start a new investigation from an installation of the release before it.
- The platforms themselves: whether an invocation loads `SKILL.md`, and whether a session
  follows the protocol. Check by hand on each platform after an install: `/ijos check`, or
  `$ijos check` in Codex, from another folder must print `IJOS-WARMUP STATUS: VERIFIED`.
- The real skills folders: the installer tests use a temporary `HOME`.
- A complete read or understanding of a file: attestation proves access to the
  sampled lines only (`SPECIFICATION.md` section 11).
