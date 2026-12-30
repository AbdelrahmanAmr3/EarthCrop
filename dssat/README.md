# The DSSAT program

EarthCrop can run crop simulations with the original
[DSSAT](https://github.com/DSSAT/dssat-csm-os) model. This folder holds the recipe that
compiles it for Windows. The DSSAT source and the finished program are not stored in Git.

| File | Purpose |
| --- | --- |
| `pins.json` | The exact DSSAT version, compiler and example data to use |
| `build.py` | Downloads them, compiles, tests and packs the program |
| `expected.csv` | Seasonal results that the program must reproduce |
| `NOTICE.txt` | Licenses of the parts inside the program |

## Build on your computer

You need Windows, Git and Python 3.11 or later. The compiler download is about 300 MB.

```powershell
python dssat/build.py
```

With [Strawberry Perl](https://strawberryperl.com) that includes GNU Fortran 13.2.0, skip that download:

```powershell
python dssat/build.py --compiler C:\Strawberry\c
```

The finished files are in `dist`: the program with its model tables, the sources, and `SHA256SUMS.txt`.

## The test

Each build runs the maize experiment UFGA8201 and compares nine seasonal values for its six
treatments with `expected.csv`. Those values came from a separate build of the same version.
One experiment shows that the program works. It does not validate the model.

## Publish

Open **Actions**, choose **DSSAT program**, then **Run workflow** on `main` and tick
**Publish a release**. The release is named `dssat-<version>-<build number>`. A published
release is never replaced, so the checksum that EarthCrop stores stays valid.

Publish only the GitHub build. A program built on your computer contains your folder names.

## Move to a new DSSAT version

Change the version, tag and commit in `pins.json` in a pull request. A new version can change
results. If the test reports differences, find the reason in the DSSAT release notes before
updating `expected.csv`, and compare again with the GPU engine in EarthCrop.
