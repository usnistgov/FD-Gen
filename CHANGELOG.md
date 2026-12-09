# Changelog

All notable changes to FD-Gen are listed here.

## [1.2.0] - 2026-12-09

### Changes that may affect existing projects

- **Burner positions can differ from v1.1.0.** If, in v1.1.0, a random burner overlapped another random burner or an obstruction in some cases, v1.2.0 places it elsewhere in those cases (see *Fire burners no longer overlap* and *Fire burners avoid obstructions* below). Inputs whose burners never overlapped anything give the same output as before. To reproduce a v1.1.0 dataset exactly, use v1.1.0.
- **`hrr_curves.csv` values change when `FIRE_BURNER_AREA` is not 1.** The column now holds the total HRR (kW), not HRRPUA (kW/m²).
- **Three bundled examples now burn the sampled HRR.** `example_NIST_Smoke_Alarms_SDC02`, `example_Single_Story_Gas_1` and `example_CSTB_Tunnel_Test_2` give FDS fires 2 to 2.8 times larger than in v1.1.0 (see *Fixed* below).

### Added

- **Fire source in one of several regions.** `&IFSL` now accepts several regions in `XB`, 6 values per region, for example `XB=0,8.7,22.1,26.3,0,4, 10,14,22.1,26.3,0,4`. For each case FD-Gen picks one region and places the burner inside it. Regions are picked in proportion to their floor area; set `REGION_WEIGHTS=0.8,0.2` (one value per region) to choose the odds yourself. With several regions, the X/Y/Z `&MRND` lines sample a fraction from 0 to 1 of the chosen region instead of a coordinate: `UNIFORM` covers the whole region, `CONSTANT=0` puts the burner on the region's floor, and `NORMAL` with `MEAN=0.5` centres it. The parameter spreadsheet gets a `<FSL> REGION` column with the region number (1, 2, ...) used in each case, and the location plot outlines each region. Inputs with a single region work exactly as before. See `test_cases/test_script_FSL_multi_region.txt`.
- **Fire burners no longer overlap.** When a script has several fire sources (several `&GFSL` lines), FD-Gen now makes sure their burners never overlap in the same case. If a fire lands on top of an earlier fire, its sampled positions are re-assigned among the cases. Each fire keeps exactly the positions sampled for it, so its distribution does not change; only which case gets which position changes. Burners that only touch are allowed, and fires on different floors never conflict. A position that fits no case at all is drawn again (see the next entry). See `test_cases/test_script_FSL_no_overlap.txt`.
- **Fire burners avoid obstructions.** A randomly placed burner no longer overlaps the obstructions in the FDS code: furniture, walls, fixed burners and any other `&OBST` line that FD-Gen does not move. A position that lands on one is drawn again from the same distribution (and region weights), and the seed used is saved with the fire's seeds. Random obstructions (`&GRXB`) change from case to case, so a burner that lands on one is moved to another case where it fits; a position that fits no case is drawn again. Burners may touch an obstruction, for example stand against a wall or on a table top, but not overlap it. `&OBST` lines with `MULT_ID` or without a 6-value `XB` are not checked, and FD-Gen says how many it skipped. Inputs whose burners never touched an obstruction give the same output as before. A fire with `PRODUCT=True` or a `USER_DEFINE` generator cannot be drawn again, so FD-Gen stops with a message instead. See `test_cases/test_script_FSL_obstacles.txt`.
- **HRR curve linked to its fire burner.** FDS gives a burner a total HRR of HRRPUA × the area of its top face. FD-Gen turns the sampled max HRR (kW) into HRRPUA by dividing by `FIRE_BURNER_AREA`, which defaults to 1 m², so a burner of another size got a different total HRR than was sampled unless `FIRE_BURNER_AREA` was set by hand. Add `FSL_ID='fire A'` to `&GHRC` and FD-Gen uses the length × width of that fire's `FIRE_BURNER_SIZE` instead. If `FIRE_BURNER_AREA` is also given and differs, FD-Gen stops with a message. Inputs without `FSL_ID` work as before. A burner that is fixed in the FDS code (no `&IFSL`/`&GFSL`) cannot use `FSL_ID`: set `FIRE_BURNER_AREA` to its top area by hand, for example `FIRE_BURNER_AREA=0.36` for a 0.6 × 0.6 burner. Note that FDS snaps obstructions to the mesh, so keep the burner size a multiple of the cell size. See `test_cases/test_script_HRC_burner_area.txt`.

### Fixed

- **`hrr_curves.csv` with a burner area other than 1 m².** The `HRR (kW)` column held HRRPUA (kW/m²) instead of the total HRR. It now holds the total HRR, the same values as the HRR plot. Projects that keep the default `FIRE_BURNER_AREA=1` are not affected.
- **Burner area in three examples.** `example_NIST_Smoke_Alarms_SDC02`, `example_Single_Story_Gas_1` and `example_CSTB_Tunnel_Test_2` used the default 1 m² area for burners of 0.36, 0.36 and 0.5 m², so FDS burned only 36–50% of the sampled HRR. Their `&GHRC` lines now take the area from the burner with `FSL_ID`.

## [1.1.0] - 2026-10-23

### Changes that may affect existing projects

- **HRR curves moved out of the parameter spreadsheet.** The two `<HRC>` columns (time and HRR samples) are no longer in `parameter_outputs.xlsx`. The full curves are now written to `PARAMETER_FILE_FOLDER/hrr_curves.csv`, one row per time step (`HRC_ID, Case, Time (s), HRR (kW)`). Scripts that read HRR curves from the spreadsheet need to read the CSV instead.
- **Repeated random seeds are replaced.** In v1.0.0 two sampler lines (`&MRND`) could receive the same random seed. Now a seed that was already used is replaced, so those sampler lines get different values than in v1.0.0. Sampler lines that never got a repeated seed keep exactly the same values. Of the bundled examples, `example_commercial`, `example_Single_Story_Gas_1` and `example_CSTB_Tunnel_Test_2` are affected. To reproduce a v1.0.0 dataset exactly, use v1.0.0.
- **FD-Gen asks before deleting an existing project folder.** Re-running a project used to delete its previous results without warning. Answer `Y` to replace them, or use `--yes`.

### Fixed

- **NumPy 2 support.** With NumPy 2.x, generated FDS files contained text such as `XB=np.float64(3.81)`, which FDS cannot read. Values are now written as plain numbers, and floating-point noise is trimmed (`5.8100000000000005` → `5.81`). The parameter spreadsheet and the text reports are fixed too.
- **HRR curves cut short in the spreadsheet.** Curves with more than 1000 points were stored as `[1. 2. ... 1800.]` with the middle values missing. They are now stored in full in `hrr_curves.csv`.
- **Text inside quotes.** Commas, `/`, `=` and argument names inside quoted text were read as syntax. This gave wrong values (`FYI='room 1, north'`), a crash (`FYI='kW/m2'`), and corrupted FDS lines (for example `ID='HRRPUA_burner'` before `HRRPUA=`). It also crashed door/window inputs (`&IDWT`) whose device IDs contain a comma, such as `'T4_(10,11)'`.
- **More than 200 seeds.** Projects with many sampler lines crashed once the list of 200 seeds ran out. There is no limit now.
- **Linux and macOS.** Folder paths were built with Windows backslashes. They now work on any operating system, for example on HPC clusters.
- FD-Gen no longer changes the working directory while it runs, and it writes nothing outside the project folder.

### Added

- Command-line options: `--yes` / `-y` (answer Y to all prompts, for batch runs), `--sample-only` (stop after sampling), `--version` and `--help`.
- Automated tests (`python -m pytest tests`). They include regression tests that compare the output of every input in `test_cases/` and `example/` with saved results.

### Changed

- `requirements.txt` now gives version ranges (for example `numpy>=1.26.4,<3`) instead of exact versions. NumPy 1.26 and 2.x are both supported.
- Python cache files are no longer tracked in git, and a `.gitignore` was added.

## [1.0.0] - 2025-03-06

First public release. See the NIST Technical Note: https://doi.org/10.6028/NIST.TN.2332
