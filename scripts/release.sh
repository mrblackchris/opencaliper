git status
git add .
git commit -m "Add single-precision converter exports"

git tag -a OpenCaliperV1.24 -m "OpenCaliperV1.24"
git push --atomic origin main refs/tags/OpenCaliperV1.24
