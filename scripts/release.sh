git status
git add .
git commit -m "Add signal resampling and selected MAT export"

git tag -a OpenCaliperV1.25 -m "OpenCaliperV1.25"
git push --atomic origin main refs/tags/OpenCaliperV1.25
