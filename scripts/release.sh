git status
git add .
git commit -m "Expose all signal tools in signal context menus"

git tag -a OpenCaliperV1.27 -m "OpenCaliperV1.27"
git push --atomic origin main refs/tags/OpenCaliperV1.27
