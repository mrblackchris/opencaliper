git status
git add .
git commit -m "Add selected MAT export precision and shared time options"

git tag -a OpenCaliperV1.26 -m "OpenCaliperV1.26"
git push --atomic origin main refs/tags/OpenCaliperV1.26
