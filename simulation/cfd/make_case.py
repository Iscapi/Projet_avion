"""
Génère un cas OpenFOAM (v1912, paquet Ubuntu `openfoam`) : demi-avion (plan de symétrie y = 0),
maillage snappyHexMesh autour de mirage_cfd.stl, simpleFoam k-omega SST.

    python3 make_case.py mesh  <dossier> <stl_mm>          -> cas de maillage
    python3 make_case.py run   <dossier> <V_kmh> <alpha_deg> -> cas de calcul (copier le maillage dans constant/polyMesh)

Variables d'environnement nécessaires pour lancer les outils : WM_PROJECT_DIR=/usr/share/openfoam
"""
import math
import os
import sys

HDR = """FoamFile
{{
    version 2.0;
    format ascii;
    class {cls};
    object {obj};
}}
"""

# Domaine (m) et maille de base
X0, X1, Y0, Y1, Z0, Z1 = -1.0, 2.5, 0.0, 1.2, -1.0, 1.2
H0 = 0.05
LEVEL_SURF = 5          # 1,56 mm sur la peau
LEVEL_FINE = 6          # 0,78 mm dans les entrées d'air, le puits de train, le support moteur

REGIONS = {  # nom: (min, max, niveau)
    "proche":   ((-0.06, 0.0, -0.07), (0.82, 0.30, 0.17), 3),
    "sillage":  ((0.55, 0.0, -0.12), (1.60, 0.32, 0.22), 2),
    "soute":    ((0.05, 0.0, -0.017), (0.672, 0.024, 0.032), 4),
    "entrees":  ((0.170, 0.010, -0.021), (0.345, 0.044, 0.013), LEVEL_FINE),
    "puits":    ((0.080, 0.0, -0.030), (0.160, 0.009, 0.010), LEVEL_FINE),
    "moteur":   ((0.655, 0.0, -0.024), (0.712, 0.021, 0.018), LEVEL_FINE),
    "antenne":  ((0.393, 0.002, 0.000), (0.407, 0.012, 0.035), LEVEL_FINE),
}

RHO = 1.225
NU = 1.5e-5
S_REF = 0.12150      # surface alaire (m2), avion complet
L_REF = 0.298        # corde aérodynamique moyenne (m)
X_CG = 0.398


def w(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


def control_dict(end, write, funcs=""):
    return HDR.format(cls="dictionary", obj="controlDict") + f"""
application simpleFoam;
startFrom latestTime;
startTime 0;
stopAt endTime;
endTime {end};
deltaT 1;
writeControl timeStep;
writeInterval {write};
purgeWrite 1;
writeFormat binary;
writePrecision 8;
writeCompression off;
timeFormat general;
timePrecision 6;
runTimeModifiable true;
functions
{{
{funcs}
}}
"""


def common(case):
    w(f"{case}/system/decomposeParDict", HDR.format(cls="dictionary", obj="decomposeParDict") + """
numberOfSubdomains 4;
method hierarchical;
coeffs { n (4 1 1); order xyz; }
hierarchicalCoeffs { n (4 1 1); order xyz; delta 0.001; }
""")
    w(f"{case}/system/meshQualityDict", HDR.format(cls="dictionary", obj="meshQualityDict") + """
#includeEtc "caseDicts/meshQualityDict"
minFaceWeight 0.02;
""")
    w(f"{case}/system/fvSchemes", HDR.format(cls="dictionary", obj="fvSchemes") + """
ddtSchemes { default steadyState; }
gradSchemes
{
    default Gauss linear;
    grad(U) cellLimited Gauss linear 1;
    grad(k) cellLimited Gauss linear 1;
    grad(omega) cellLimited Gauss linear 1;
}
divSchemes
{
    default none;
    div(phi,U) bounded Gauss linearUpwind grad(U);
    div(phi,k) bounded Gauss upwind;
    div(phi,omega) bounded Gauss upwind;
    div((nuEff*dev2(T(grad(U))))) Gauss linear;
    div(div(phi,U)) Gauss linear;
}
laplacianSchemes { default Gauss linear limited corrected 0.33; }
interpolationSchemes { default linear; }
snGradSchemes { default limited corrected 0.33; }
wallDist { method meshWave; }
""")
    w(f"{case}/system/fvSolution", HDR.format(cls="dictionary", obj="fvSolution") + """
solvers
{
    p { solver GAMG; smoother GaussSeidel; tolerance 1e-7; relTol 0.05; }
    Phi { solver GAMG; smoother GaussSeidel; tolerance 1e-6; relTol 0.01; }
    "(U|k|omega)" { solver smoothSolver; smoother GaussSeidel; nSweeps 2; tolerance 1e-8; relTol 0.1; }
}
SIMPLE
{
    nNonOrthogonalCorrectors 1;
    consistent no;
    residualControl { p 1e-5; U 1e-6; "(k|omega)" 1e-6; }
}
potentialFlow { nNonOrthogonalCorrectors 5; }
relaxationFactors
{
    fields { p 0.3; }
    equations { U 0.7; k 0.6; omega 0.6; }
}
""")


def mesh_case(case, stl_m):
    common(case)
    nx, ny, nz = (round((X1 - X0) / H0), round((Y1 - Y0) / H0), round((Z1 - Z0) / H0))
    w(f"{case}/system/blockMeshDict", HDR.format(cls="dictionary", obj="blockMeshDict") + f"""
scale 1;
vertices
(
    ({X0} {Y0} {Z0}) ({X1} {Y0} {Z0}) ({X1} {Y1} {Z0}) ({X0} {Y1} {Z0})
    ({X0} {Y0} {Z1}) ({X1} {Y0} {Z1}) ({X1} {Y1} {Z1}) ({X0} {Y1} {Z1})
);
blocks ( hex (0 1 2 3 4 5 6 7) ({nx} {ny} {nz}) simpleGrading (1 1 1) );
boundary
(
    farfield {{ type patch; faces ( (0 4 7 3) (1 2 6 5) (3 7 6 2) (0 3 2 1) (4 5 6 7) ); }}
    sym {{ type symmetryPlane; faces ( (0 1 5 4) ); }}
);
""")
    w(f"{case}/system/controlDict", control_dict(1, 1))
    w(f"{case}/system/surfaceFeatureExtractDict", HDR.format(cls="dictionary", obj="surfaceFeatureExtractDict") + """
mirage.stl
{
    extractionMethod extractFromSurface;
    includedAngle 140;
    subsetFeatures { nonManifoldEdges no; openEdges yes; }
    writeObj no;
}
""")
    regs_geo = "\n".join(f"    {n} {{ type searchableBox; min ({a[0]} {a[1]} {a[2]}); max ({b[0]} {b[1]} {b[2]}); }}"
                         for n, (a, b, _) in REGIONS.items())
    regs_ref = "\n".join(f"        {n} {{ mode inside; levels ((1e15 {lv})); }}" for n, (_, _, lv) in REGIONS.items())
    w(f"{case}/system/snappyHexMeshDict", HDR.format(cls="dictionary", obj="snappyHexMeshDict") + f"""
castellatedMesh true;
snap true;
addLayers false;
geometry
{{
    mirage.stl {{ type triSurfaceMesh; name mirage; }}
{regs_geo}
}}
castellatedMeshControls
{{
    maxLocalCells 3000000;
    maxGlobalCells 9000000;
    minRefinementCells 10;
    maxLoadUnbalance 0.10;
    nCellsBetweenLevels 3;
    features ( {{ file "mirage.eMesh"; level {LEVEL_FINE}; }} );
    refinementSurfaces
    {{
        mirage {{ level ({LEVEL_SURF} {LEVEL_SURF}); patchInfo {{ type wall; }} }}
    }}
    resolveFeatureAngle 30;
    refinementRegions
    {{
{regs_ref}
    }}
    locationInMesh (1.5013 0.6017 0.5021);
    allowFreeStandingZoneFaces true;
}}
snapControls
{{
    nSmoothPatch 3;
    tolerance 2.0;
    nSolveIter 60;
    nRelaxIter 5;
    nFeatureSnapIter 10;
    implicitFeatureSnap false;
    explicitFeatureSnap true;
    multiRegionFeatureSnap false;
}}
addLayersControls
{{
    relativeSizes true;
    layers {{ }}
    expansionRatio 1.2;
    finalLayerThickness 0.4;
    minThickness 0.1;
    nGrow 0;
    featureAngle 60;
    slipFeatureAngle 30;
    nRelaxIter 3;
    nSmoothSurfaceNormals 1;
    nSmoothNormals 3;
    nSmoothThickness 10;
    maxFaceThicknessRatio 0.5;
    maxThicknessToMedialRatio 0.3;
    minMedialAxisAngle 90;
    nBufferCellsNoExtrude 0;
    nLayerIter 50;
}}
meshQualityControls
{{
    #include "meshQualityDict"
    nSmoothScale 4;
    errorReduction 0.75;
}}
writeFlags ( scalarLevels );
mergeTolerance 1e-6;
""")
    os.makedirs(f"{case}/constant/triSurface", exist_ok=True)
    if stl_m:
        import shutil
        shutil.copy(stl_m, f"{case}/constant/triSurface/mirage.stl")


def run_case(case, v_kmh, alpha_deg, n_iter=1200):
    common(case)
    U = v_kmh / 3.6
    a = math.radians(alpha_deg)
    ux, uz = U * math.cos(a), U * math.sin(a)
    k0 = 1.5 * (0.005 * U) ** 2
    om0 = k0 / (NU * 1.0)
    lift = (-math.sin(a), 0, math.cos(a))
    drag = (math.cos(a), 0, math.sin(a))
    funcs = f"""
    forces
    {{
        type forceCoeffs;
        libs ("libforces.so");
        writeControl timeStep;
        writeInterval 1;
        patches (mirage);
        rho rhoInf;
        rhoInf {RHO};
        liftDir ({lift[0]:.6f} 0 {lift[2]:.6f});
        dragDir ({drag[0]:.6f} 0 {drag[2]:.6f});
        CofR ({X_CG} 0 0);
        pitchAxis (0 1 0);
        magUInf {U:.6f};
        lRef {L_REF};
        Aref {S_REF / 2};
    }}
"""
    # NB : le paquet Ubuntu openfoam 1912 plante sur tout functionObject (erreur IOstream "sha1") :
    # les efforts et débits sont calculés après coup en Python (post_cfd.py). funcs est gardé pour référence.
    w(f"{case}/system/controlDict", control_dict(n_iter, n_iter, ""))
    hdrv = lambda obj: HDR.format(cls="volVectorField", obj=obj)
    hdrs = lambda obj: HDR.format(cls="volScalarField", obj=obj)
    w(f"{case}/0/U", hdrv("U") + f"""
dimensions [0 1 -1 0 0 0 0];
internalField uniform ({ux:.6f} 0 {uz:.6f});
boundaryField
{{
    farfield {{ type freestreamVelocity; freestreamValue uniform ({ux:.6f} 0 {uz:.6f}); value uniform ({ux:.6f} 0 {uz:.6f}); }}
    sym {{ type symmetryPlane; }}
    mirage {{ type noSlip; }}
}}
""")
    w(f"{case}/0/p", hdrs("p") + """
dimensions [0 2 -2 0 0 0 0];
internalField uniform 0;
boundaryField
{
    farfield { type freestreamPressure; freestreamValue uniform 0; value uniform 0; }
    sym { type symmetryPlane; }
    mirage { type zeroGradient; }
}
""")
    w(f"{case}/0/k", hdrs("k") + f"""
dimensions [0 2 -2 0 0 0 0];
internalField uniform {k0:.6e};
boundaryField
{{
    farfield {{ type inletOutlet; inletValue uniform {k0:.6e}; value uniform {k0:.6e}; }}
    sym {{ type symmetryPlane; }}
    mirage {{ type kqRWallFunction; value uniform {k0:.6e}; }}
}}
""")
    w(f"{case}/0/omega", hdrs("omega") + f"""
dimensions [0 0 -1 0 0 0 0];
internalField uniform {om0:.6e};
boundaryField
{{
    farfield {{ type inletOutlet; inletValue uniform {om0:.6e}; value uniform {om0:.6e}; }}
    sym {{ type symmetryPlane; }}
    mirage {{ type omegaWallFunction; value uniform {om0:.6e}; }}
}}
""")
    w(f"{case}/0/nut", hdrs("nut") + """
dimensions [0 2 -1 0 0 0 0];
internalField uniform 0;
boundaryField
{
    farfield { type calculated; value uniform 0; }
    sym { type symmetryPlane; }
    mirage { type nutUSpaldingWallFunction; value uniform 0; }
}
""")
    w(f"{case}/constant/transportProperties", HDR.format(cls="dictionary", obj="transportProperties") + f"""
transportModel Newtonian;
nu {NU};
""")
    w(f"{case}/constant/turbulenceProperties", HDR.format(cls="dictionary", obj="turbulenceProperties") + """
simulationType RAS;
RAS { RASModel kOmegaSST; turbulence on; printCoeffs off; }
""")


if __name__ == "__main__":
    mode, case = sys.argv[1], sys.argv[2]
    if mode == "mesh":
        mesh_case(case, sys.argv[3] if len(sys.argv) > 3 else None)
    else:
        run_case(case, float(sys.argv[3]), float(sys.argv[4]), int(sys.argv[5]) if len(sys.argv) > 5 else 1200)
    w(f"{case}/case.foam", "")
    print("cas écrit :", case)
