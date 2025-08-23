import omni.ext

from .drone_movement import DroneMovementHandler
from .ui_components import UIComponents
from .gamepad_events import GamepadEventHandler
from .sphere_material import SphereMaterialHandler
from .emitter_manager import EmitterManager
from .animation_manager import AnimationManager
from .camera_manager import CameraManager

class bahGamepadDemoExtension(omni.ext.IExt):
    def on_startup(self, ext_id):
        try:
            # Try to get the stage
            try:
                self.stage = omni.usd.get_context().get_stage()
            except Exception as e:
                print(f"Error: Could not get stage: {e}")
                raise RuntimeError("Stage not available")
            
            # Check if stage is valid
            if not self.stage:
                print("Error: Could not get valid stage")
                raise RuntimeError("Stage not available")

            # Initialize emitter manager with error handling
            try:
                self.emitter_manager = EmitterManager()
            except Exception as e:
                print(f"Warning: Failed to initialize emitter manager: {e}")
                self.emitter_manager = None
            
            # Initialize sphere material handler with error handling
            try:
                if self.emitter_manager:
                    self.sphere_material_handler = SphereMaterialHandler(self.stage, self.emitter_manager)
                    self.sphere_material_handler.create_spheres_for_emitters()
                else:
                    print("Warning: Cannot initialize sphere material handler without emitter manager")
                    self.sphere_material_handler = None
            except Exception as e:
                print(f"Warning: Failed to initialize sphere material handler: {e}")
                self.sphere_material_handler = None
            
            # Initialize drone movement handler with error handling
            try:
                self.drone_movement_handler = DroneMovementHandler(self.stage)
            except Exception as e:
                print(f"Warning: Failed to initialize drone movement handler: {e}")
                self.drone_movement_handler = None
            
            # Initialize gamepad event handler with error handling
            try:
                if self.drone_movement_handler:
                    self.gamepad_event_handler = GamepadEventHandler(self.stage, self.drone_movement_handler)
                else:
                    print("Warning: Cannot initialize gamepad event handler without drone movement handler")
                    self.gamepad_event_handler = None
            except Exception as e:
                print(f"Warning: Failed to initialize gamepad event handler: {e}")
                self.gamepad_event_handler = None
            
            # Initialize animation manager with error handling
            try:
                if self.emitter_manager:
                    self.animation_manager = AnimationManager(self.stage, self.emitter_manager)
                else:
                    print("Warning: Cannot initialize animation manager without emitter manager")
                    self.animation_manager = None
            except Exception as e:
                print(f"Warning: Failed to initialize animation manager: {e}")
                self.animation_manager = None
            
            # Initialize camera manager with error handling
            try:
                self.camera_manager = CameraManager()
                print(f"CameraManager initialized: {type(self.camera_manager)}")
            except Exception as e:
                print(f"Warning: Failed to initialize camera manager: {e}")
                self.camera_manager = None
            
            # Initialize UI components with error handling
            try:
                # Check if we have at least some components available
                if not any([self.gamepad_event_handler, self.animation_manager, self.camera_manager, self.emitter_manager]):
                    print("Warning: No core components available, skipping UI initialization")
                    self.ui_components = None
                else:
                    # Check if extension ID is valid
                    if not ext_id:
                        print("Warning: Extension ID is not valid, skipping UI initialization")
                        self.ui_components = None
                    else:
                        self.ui_components = UIComponents(
                            ext_id,
                            self.gamepad_event_handler,
                            self.sphere_material_handler,
                            self.emitter_manager,
                            self.animation_manager,
                            self.camera_manager
                            )
            except Exception as e:
                print(f"Warning: Failed to initialize UI components: {e}")
                self.ui_components = None
            
            # Log initialization status
            try:
                print("Extension initialized with:")
                print(f"  - Stage: {'Available' if self.stage else 'Not available'}")
                print(f"  - Emitter manager: {'Available' if self.emitter_manager else 'Not available'}")
                print(f"  - Sphere material handler: {'Available' if self.sphere_material_handler else 'Not available'}")
                print(f"  - Drone movement handler: {'Available' if self.drone_movement_handler else 'Not available'}")
                print(f"  - Gamepad event handler: {'Available' if self.gamepad_event_handler else 'Not available'}")
                print(f"  - Animation manager: {'Available' if self.animation_manager else 'Not available'}")
                print(f"  - Camera manager: {'Available' if self.camera_manager else 'Not available'}")
                print(f"  - UI components: {'Available' if self.ui_components else 'Not available'}")
            except Exception as e:
                print(f"Warning: Could not log initialization status: {e}")
                
        except Exception as e:
            print(f"Error during extension startup: {e}")
            # Try to clean up what we can
            try:
                if hasattr(self, 'animation_manager') and self.animation_manager:
                    self.animation_manager.shutdown()
            except Exception as cleanup_e:
                print(f"Warning: Could not clean up animation manager: {cleanup_e}")
            
            try:
                if hasattr(self, 'ui_components') and self.ui_components:
                    self.ui_components.shutdown()
            except Exception as cleanup_e:
                print(f"Warning: Could not clean up UI components: {cleanup_e}")
            
            try:
                if hasattr(self, 'sphere_material_handler') and self.sphere_material_handler:
                    self.sphere_material_handler.shutdown()
            except Exception as cleanup_e:
                print(f"Warning: Could not clean up sphere material handler: {cleanup_e}")
            
            try:
                if hasattr(self, 'emitter_manager') and self.emitter_manager:
                    self.emitter_manager.shutdown()
            except Exception as cleanup_e:
                print(f"Warning: Could not clean up emitter manager: {cleanup_e}")
            
            try:
                if hasattr(self, 'gamepad_event_handler') and self.gamepad_event_handler:
                    self.gamepad_event_handler.shutdown()
            except Exception as cleanup_e:
                print(f"Warning: Could not clean up gamepad event handler: {cleanup_e}")
            
            try:
                if hasattr(self, 'drone_movement_handler') and self.drone_movement_handler:
                    self.drone_movement_handler.shutdown()
            except Exception as cleanup_e:
                print(f"Warning: Could not clean up drone movement handler: {cleanup_e}")
            
            try:
                if hasattr(self, 'camera_manager') and self.camera_manager:
                    self.camera_manager.shutdown()
            except Exception as cleanup_e:
                print(f"Warning: Could not clean up camera manager: {cleanup_e}")
            
            raise

    def on_shutdown(self):
        try:
            if hasattr(self, 'gamepad_event_handler') and self.gamepad_event_handler:
                try:
                    self.gamepad_event_handler.shutdown()
                except Exception as e:
                    print(f"Warning: Error shutting down gamepad event handler: {e}")
                    
            if hasattr(self, 'ui_components') and self.ui_components:
                try:
                    self.ui_components.shutdown()
                except Exception as e:
                    print(f"Warning: Error shutting down UI components: {e}")
                    
            if hasattr(self, 'emitter_manager') and self.emitter_manager:
                try:
                    self.emitter_manager.shutdown()
                except Exception as e:
                    print(f"Warning: Error shutting down emitter manager: {e}")
                    
            if hasattr(self, 'sphere_material_handler') and self.sphere_material_handler:
                try:
                    self.sphere_material_handler.shutdown()
                except Exception as e:
                    print(f"Warning: Error shutting down sphere material handler: {e}")
                    
            if hasattr(self, 'animation_manager') and self.animation_manager:
                try:
                    self.animation_manager.shutdown()
                except Exception as e:
                    print(f"Warning: Error shutting down animation manager: {e}")
                    
            if hasattr(self, 'camera_manager') and self.camera_manager:
                try:
                    self.camera_manager.shutdown()
                except Exception as e:
                    print(f"Warning: Error shutting down camera manager: {e}")
                    
            print("[bah.gamepad.demo] bah gamepad demo shutdown")
        except Exception as e:
            print(f"Error during extension shutdown: {e}")
