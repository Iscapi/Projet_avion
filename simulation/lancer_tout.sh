#!/bin/bash
# Chaîne complète de simulation du Mirage 50 (Ubuntu 24.04 : apt install openfoam xfoil ;
# pip install cadquery trimesh shapely pyvista scipy matplotlib). Durée : ~2 h sur 4 cœurs.
set -e
export WM_PROJECT_DIR=/usr/share/openfoam
S=$(cd "$(dirname "$0")" && pwd)
R=${1:-$S/resultats}
mkdir -p $R/geom $R/post
# 1. géométrie de calcul (STL étanche, en mètres)
python3 $S/geom_cfd.py $R/geom
python3 -c "import trimesh; m=trimesh.load('$R/geom/mirage_cfd.stl'); m.merge_vertices(); trimesh.repair.fill_holes(m); m.apply_scale(0.001); m.export('$R/geom/mirage_m.stl')"
# 2. maillage (snappyHexMesh, 4 cœurs)
python3 $S/cfd/make_case.py mesh $R/mesh $R/geom/mirage_m.stl
(cd $R/mesh && blockMesh && surfaceFeatureExtract && decomposePar -force \
  && mpirun -np 4 snappyHexMesh -parallel -overwrite && reconstructParMesh -constant) > $R/mesh/log.mesh 2>&1
# 3. calculs CFD : vitesse (km/h) et incidence (°)
for va in "30 14" "40 8.5" "60 4" "80 2.3"; do
  set -- $va; c=$R/cfd_$1
  python3 $S/cfd/make_case.py run $c $1 $2 700
  mkdir -p $c/constant/polyMesh && cp $R/mesh/constant/polyMesh/{boundary,faces,neighbour,owner,points} $c/constant/polyMesh/
  # 100 itérations en upwind (démarrage robuste), puis linearUpwind jusqu'à 700
  (cd $c && sed -i 's/div(phi,U) bounded Gauss linearUpwind grad(U);/div(phi,U) bounded Gauss upwind;/' system/fvSchemes \
    && sed -i 's/^endTime .*/endTime 100;/; s/^writeInterval .*/writeInterval 100;/' system/controlDict \
    && decomposePar -force && mpirun -np 4 simpleFoam -parallel \
    && sed -i 's/div(phi,U) bounded Gauss upwind;/div(phi,U) bounded Gauss linearUpwind grad(U);/' system/fvSchemes \
    && sed -i 's/^endTime .*/endTime 700;/; s/^writeInterval .*/writeInterval 700;/' system/controlDict \
    && mpirun -np 4 simpleFoam -parallel \
    && reconstructPar -latestTime) > $c/log.run 2>&1
  python3 $S/cfd/post_cfd.py $c $1 $2 $R/post
done
# 4. profil (XFoil), aile complète (VLM), circuit interne (1D)
python3 $S/profil_xfoil.py $R/xfoil 4
python3 $S/aile_vlm.py $R/vlm
python3 $S/circuit_interne.py $R/post $R/post
# 5. figures et page
python3 $S/figures.py $R/post $S/../docs/simulation/img
python3 $S/rapport_data.py $R/post $R/vlm/vlm.json $R/xfoil/xfoil.json $R/post/circuit_interne.json $R/donnees.json
python3 $S/build_page.py $R/donnees.json $S/../docs/simulation/index.html
