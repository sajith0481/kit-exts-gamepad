import omni.kit.commands
from pxr import Sdf, Gf, UsdGeom, Usd
#from cesium.omniverse.api.globe_anchor import anchor_xform_at_path
from cesium.usd.plugins.CesiumUsdSchemas import (
    GlobeAnchorAPI as CesiumGlobeAnchorAPI
)

class SphereMaterialHandler:
    def __init__(self, stage, emitter_manager):
        try:
            self.stage = stage
            self.emitter_manager = emitter_manager
            self.sphere_prims = {}  # Dictionary to map emitter names to sphere prims
            
            # Don't want to keep creating more materials
            self.material_path = '/World/Looks/Clear_Glass'
            if self.stage.GetPrimAtPath(self.material_path).GetPrim().IsValid():
                return None
            
            # self.clean_up_old_emitters()
            
            # create prim to hold materials
            omni.kit.commands.execute(
                'CreatePrim',
                prim_path='/World/Looks',
                prim_type='Scope',
                select_new_prim=False)
            
            # create prim to hold emitters
            omni.kit.commands.execute(
                'CreatePrim',
                prim_path='/World/emitters',
                prim_type='Scope',
                select_new_prim=False)
            
            # Create the material path
            omni.kit.commands.execute(
                'CreateAndBindMdlMaterialFromLibrary',
                mdl_name='http://omniverse-content-production.s3-us-west-2.amazonaws.com/Materials/Base/Glass/Clear_Glass.mdl',
                mtl_name='Clear_Glass',
                mtl_created_list=[self.material_path],
                select_new_prim=False)
            
            # create the material prim
            omni.kit.commands.execute(
                'CreateMdlMaterialPrim',
                mtl_url='http://omniverse-content-production.s3-us-west-2.amazonaws.com/Materials/Base/Glass/Clear_Glass.mdl',
                mtl_name='Clear_Glass',
                mtl_path=self.material_path,
                select_new_prim=False)
            
            # make material red
            omni.kit.commands.execute(
                'ChangeProperty',
                prop_path=Sdf.Path(f"{self.material_path}/Shader.inputs:glass_color"),
                value=Gf.Vec3f(1.0, 0.0, 0.0),
                prev=None,
                )
        except Exception as e:
            print(f"Error initializing sphere material handler: {e}")
            # Create minimal safe state
            self.stage = stage
            self.emitter_manager = emitter_manager
            self.sphere_prims = {}
            self.material_path = None

    def create_spheres_for_emitters(self):
        try:
            # Iterate through emitters and create spheres
            for emitter in self.emitter_manager.get_emitters():
                self.create_or_update_sphere(emitter)
        except Exception as e:
            print(f"Error creating spheres for emitters: {e}")

    def create_or_update_sphere(self, emitter):
        try:
            # Create or update a sphere based on emitter data
            prim_name = emitter['prim_name']
            sphere_path = self.create_sphere(emitter)
            if sphere_path:  # Only store the path if it's not None
                self.sphere_prims[prim_name] = sphere_path
        except Exception as e:
            print(f"Error creating/updating sphere for emitter {emitter.get('prim_name', 'unknown')}: {e}")

    def create_sphere(self, emitter):
        try:
            # don't create empty spheres
            if emitter['radius'] == 0:
                return None
            
            # Check if material path is available
            if not self.material_path:
                print("Warning: Material path not available, skipping sphere creation")
                return None
            
            sphere_path = f"/World/emitters/{emitter['prim_name']}"
            if not self.stage.GetPrimAtPath(sphere_path).IsValid():
                # Create Sphere
                omni.kit.commands.execute(
                    'CreateMeshPrimWithDefaultXform',
                    prim_type='Sphere',
                    prim_path=sphere_path,
                    select_new_prim=False,
                    prepend_default_prim=True)
            
            # Bind the material to the new sphere
            omni.kit.commands.execute(
                'BindMaterial',
                prim_path=Sdf.Path(sphere_path),
                material_path=Sdf.Path(self.material_path),
                strength=None)
            
            # set global anchor
            sphere_prim = self.stage.GetPrimAtPath(sphere_path)
            globe_anchor = CesiumGlobeAnchorAPI.Apply(sphere_prim)
            globe_anchor.GetAnchorLatitudeAttr().Set(emitter['latitude'])
            globe_anchor.GetAnchorLongitudeAttr().Set(emitter['longitude'])
            globe_anchor.GetAnchorHeightAttr().Set(emitter['height'])

            # Execute the command to scale the sphere
            radius = emitter['radius']
            omni.kit.commands.execute(
                'ChangeProperty',
                prop_path=Sdf.Path(f"{sphere_path}.xformOp:scale"),
                value=Gf.Vec3d(radius, radius, radius),
                prev=None)

            return sphere_path
        except Exception as e:
            print(f"Error creating sphere for emitter {emitter.get('prim_name', 'unknown')}: {e}")
            return None


    def clean_up_old_emitters(self):
        try:
            self.stage.GetPrimAtPath(Sdf.Path("/World/emitters")).SetActive(False)
        except Exception as e:
            print(f"Error cleaning up old emitters: {e}")

    def delete_sphere(self, prim_name):
        try:
            if prim_name in self.sphere_prims:
                sphere_path = self.sphere_prims[prim_name]
                if sphere_path:  # Check if sphere_path is not None
                    omni.kit.commands.execute(
                        'DeletePrims',
                        paths=[Sdf.Path(sphere_path)],
                        destructive=False)
                del self.sphere_prims[prim_name]
            else:
                print(f"No sphere found with prim_name: {prim_name}")
        except Exception as e:
            print(f"Error deleting sphere {prim_name}: {e}")

    def shutdown(self):
        try:
            # self.clean_up_old_emitters()
            pass
        except Exception as e:
            print(f"Error during sphere material handler shutdown: {e}")
