import carb
import omni.timeline
from pxr import Gf, UsdGeom, Usd, Sdf
import omni.kit.commands
import omni
import time



class AnimationManager:
    def __init__(self, stage, emitter_manager):
        try:
            self._app_window = omni.appwindow.get_default_app_window()
            self.stage = stage
            self.emitter_manager = emitter_manager
            
            # Check if stage is valid
            if not self.stage:
                print("Warning: Stage is not valid during animation manager initialization")
                self.stage = None
            
            # subscribe to timeline
            self.itimeline = omni.timeline.get_timeline_interface()
            self._time_sub = self.itimeline.get_timeline_event_stream().create_subscription_to_pop(
                self._on_timeline_event,
                name='timer event'
            )

            # Callback for UI updates
            self.ui_update_callback = None

            # Animation Mode
            self.animation_mode = 1  # 0 for animation on, 1 for animation off
            # Define the range and steps for radius values for emitter 2
            self.min_radius = 2000
            self.max_radius = 5000
            self.radius_step = 50  # Adjust the step size as needed
            self.radius_values = list(range(self.min_radius, self.max_radius, self.radius_step)) + \
                                 list(range(self.max_radius, self.min_radius, -self.radius_step))
            self.current_index = 0

            # Updates per second and time tracking
            self.updates_per_second = 7  # Adjust as needed
            self.last_update_time = time.time()

            # Manage example emitter - store the emitter info but get fresh prim references when needed
            try:
                self.emitter = self.emitter_manager.get_emitter(2)
                if not self.emitter:
                    print("Warning: Emitter 2 not found during initialization")
                    self.emitter = None
                    self.sphere_path = None
                else:
                    self.sphere_path = f"/World/emitters/{self.emitter['prim_name']}"
            except Exception as e:
                print(f"Error during initialization: {e}")
                self.emitter = None
                self.sphere_path = None
            # Don't store the attribute reference - get it fresh each time
        except Exception as e:
            print(f"Error during animation manager initialization: {e}")
            # Create minimal safe state
            self.stage = None
            self.emitter_manager = None
            self.emitter = None
            self.sphere_path = None
            self.animation_mode = 1
            self.itimeline = None
            self._time_sub = None
            self.ui_update_callback = None

    def set_ui_update_callback(self, callback):
        """Set the callback function to update the UI when animation status changes"""
        self.ui_update_callback = callback

    def _notify_ui_update(self):
        """Notify the UI to update if callback is set"""
        if self.ui_update_callback:
            try:
                self.ui_update_callback()
            except Exception as e:
                print(f"Error calling UI update callback: {e}")
                # Clear the callback if it's causing errors
                self.ui_update_callback = None

    def _on_timeline_event(self, e: carb.events.IEvent):
        try:
            if self.animation_mode == 0:
                # Check if we're ready for animation before proceeding
                if not self.is_ready_for_animation():
                    print("Warning: Animation manager not ready, turning animation off")
                    self.animation_mode = 1
                    self._notify_ui_update()
                    return
                    
                # Check if required attributes are available
                if not hasattr(self, 'last_update_time') or not hasattr(self, 'updates_per_second') or not hasattr(self, 'radius_values') or not hasattr(self, 'current_index'):
                    print("Warning: Required animation attributes not available, turning animation off")
                    self.animation_mode = 1
                    self._notify_ui_update()
                    return
                    
                current_time = time.time()
                time_since_last_update = current_time - self.last_update_time
                # Check if it's time to update based on updates_per_second
                if time_since_last_update >= 1 / self.updates_per_second:
                    self.last_update_time = current_time
                    new_radius = self.radius_values[self.current_index]
                    print(f"Animation frame: updating radius to {new_radius} for {self.sphere_path}")
                    self.update_radius(new_radius)
                    self.current_index = (self.current_index + 1) % len(self.radius_values)
                    
                    # Check if we're still ready after the update
                    if not self.is_ready_for_animation():
                        print("Warning: Animation manager became unready during animation, turning animation off")
                        self.animation_mode = 1
                        self._notify_ui_update()
                        return
                        
                    # Safety check: if we've had too many consecutive failures, stop animation
                    if hasattr(self, '_consecutive_failures'):
                        self._consecutive_failures = 0
                    else:
                        self._consecutive_failures = 0
        except Exception as e:
            print(f"Unexpected error in timeline event handler: {e}")
            # Stop animation on unexpected errors
            self.stop_animation_safely()

    def update_radius(self, radius):
        # Check if we have a valid sphere path
        if not self.sphere_path:
            print("Warning: No valid sphere path available for animation")
            return
            
        # Check if stage is valid
        if not self.stage:
            print("Warning: Stage is not valid")
            return
            
        # Validate radius value
        if not isinstance(radius, (int, float)) or radius <= 0:
            print(f"Warning: Invalid radius value: {radius}")
            return
            
        # Validate radius values array
        if not hasattr(self, 'radius_values') or not self.radius_values:
            print("Warning: Radius values array is not valid")
            return
            
        # Validate current index
        if not hasattr(self, 'current_index') or self.current_index >= len(self.radius_values):
            print(f"Warning: Current index {getattr(self, 'current_index', 'undefined')} is out of bounds")
            return
            
        # Get fresh references to the prim and attribute each time
        try:
            sphere_prim = self.stage.GetPrimAtPath(self.sphere_path)
            if sphere_prim and sphere_prim.IsValid():
                radius_attribute = sphere_prim.GetAttribute("xformOp:scale")
                if radius_attribute:
                    radius_attribute.Set(Gf.Vec3d(1000, 1000, radius))
                else:
                    print(f"Warning: Could not get radius attribute for {self.sphere_path}")
            else:
                print(f"Warning: Could not get valid prim for {self.sphere_path}")
                # Try to refresh the emitter reference and retry once
                print("Attempting to refresh emitter reference...")
                self.refresh_emitter_reference()
                sphere_prim = self.stage.GetPrimAtPath(self.sphere_path)
                if sphere_prim and sphere_prim.IsValid():
                    radius_attribute = sphere_prim.GetAttribute("xformOp:scale")
                    if radius_attribute:
                        radius_attribute.Set(Gf.Vec3d(1000, 1000, radius))
                        print("Successfully updated radius after refreshing emitter reference")
                    else:
                        print(f"Still could not get radius attribute after refresh")
                else:
                    print(f"Still could not get valid prim after refresh")
        except Exception as e:
            print(f"Error updating radius: {e}")
            # Track consecutive failures
            if not hasattr(self, '_consecutive_failures'):
                self._consecutive_failures = 0
            self._consecutive_failures += 1
            
            # If we've had too many consecutive failures, stop animation
            if self._consecutive_failures >= 3:
                print(f"Too many consecutive failures ({self._consecutive_failures}), stopping animation")
                self.stop_animation_safely()
                return
            
            # Try to refresh and retry once more
            try:
                print("Attempting to refresh emitter reference due to error...")
                self.refresh_emitter_reference()
                sphere_prim = self.stage.GetPrimAtPath(self.sphere_path)
                if sphere_prim and sphere_prim.IsValid():
                    radius_attribute = sphere_prim.GetAttribute("xformOp:scale")
                    if radius_attribute:
                        radius_attribute.Set(Gf.Vec3d(1000, 1000, radius))
                        print("Successfully updated radius after error recovery")
                        self._consecutive_failures = 0  # Reset failure counter on success
                    else:
                        print(f"Still could not get radius attribute after refresh")
                else:
                    print(f"Still could not get valid prim after refresh")
            except Exception as retry_e:
                print(f"Failed to recover from error: {retry_e}")
                # Increment failure counter on retry failure
                self._consecutive_failures += 1

    def refresh_emitter_reference(self):
        """Refresh the emitter reference and sphere path in case emitter data has changed"""
        try:
            # Validate emitter manager
            if not self.emitter_manager or not hasattr(self.emitter_manager, 'get_emitter'):
                print("Warning: Emitter manager is not valid")
                self.emitter = None
                self.sphere_path = None
                self._notify_ui_update()
                return
            
            # Validate stage
            if not self.stage:
                print("Warning: Stage is not valid")
                self.emitter = None
                self.sphere_path = None
                self._notify_ui_update()
                return
            
            self.emitter = self.emitter_manager.get_emitter(2)
            if self.emitter:
                self.sphere_path = f"/World/emitters/{self.emitter['prim_name']}"
                print(f"Refreshed emitter reference: {self.sphere_path}")
            else:
                print("Warning: Could not get emitter 2 from emitter manager")
                self.emitter = None
                self.sphere_path = None
        except Exception as e:
            print(f"Error refreshing emitter reference: {e}")
            self.emitter = None
            self.sphere_path = None
        
        # Notify UI to update
        self._notify_ui_update()

    def set_animation_target(self, emitter_index):
        """Set the animation target to a different emitter index"""
        try:
            # Validate emitter manager
            if not self.emitter_manager or not hasattr(self.emitter_manager, 'get_emitter'):
                print("Warning: Emitter manager is not valid")
                self.emitter = None
                self.sphere_path = None
                self._notify_ui_update()
                return
            
            # Validate stage
            if not self.stage:
                print("Warning: Stage is not valid")
                self.emitter = None
                self.sphere_path = None
                self._notify_ui_update()
                return
            
            # Validate emitter index
            if not isinstance(emitter_index, int) or emitter_index < 0:
                print(f"Warning: Invalid emitter index: {emitter_index}")
                return
            
            self.emitter = self.emitter_manager.get_emitter(emitter_index)
            if self.emitter:
                self.sphere_path = f"/World/emitters/{self.emitter['prim_name']}"
                print(f"Animation target set to emitter {emitter_index}: {self.sphere_path}")
            else:
                print(f"Warning: Could not get emitter {emitter_index} from emitter manager")
                self.emitter = None
                self.sphere_path = None
        except Exception as e:
            print(f"Error setting animation target: {e}")
            self.emitter = None
            self.sphere_path = None
        
        # Notify UI to update
        self._notify_ui_update()

    def reinitialize(self):
        """Reinitialize the animation manager with fresh references"""
        print("Reinitializing animation manager...")
        
        try:
            # Validate emitter manager
            if not self.emitter_manager or not hasattr(self.emitter_manager, 'get_emitter'):
                print("Warning: Emitter manager is not valid during reinitialization")
                self.emitter = None
                self.sphere_path = None
                self._notify_ui_update()
                return
            
            # Validate stage
            if not self.stage:
                print("Warning: Stage is not valid during reinitialization")
                self.emitter = None
                self.sphere_path = None
                self._notify_ui_update()
                return
            
            self.emitter = self.emitter_manager.get_emitter(2)
            if not self.emitter:
                print("Warning: Emitter 2 not found during reinitialization")
                self.emitter = None
                self.sphere_path = None
            else:
                self.sphere_path = f"/World/emitters/{self.emitter['prim_name']}"
                print(f"Reinitialized with emitter: {self.sphere_path}")
        except Exception as e:
            print(f"Error during reinitialization: {e}")
            self.emitter = None
            self.sphere_path = None
        
        # Notify UI to update
        self._notify_ui_update()

    def get_status_info(self):
        """Get detailed status information for debugging"""
        status = {
            'animation_mode': self.animation_mode,
            'emitter': self.emitter,
            'sphere_path': self.sphere_path,
            'is_ready': self.is_ready_for_animation(),
            'current_radius_index': self.current_index,
            'total_radius_values': len(self.radius_values),
            'consecutive_failures': getattr(self, '_consecutive_failures', 0),
            'stage_valid': self.stage is not None and hasattr(self.stage, 'GetPrimAtPath'),
            'emitter_manager_valid': self.emitter_manager is not None and hasattr(self.emitter_manager, 'get_emitter')
        }
        return status

    def stop_animation_safely(self):
        """Safely stop animation and reset to a safe state"""
        print("Safely stopping animation...")
        self.animation_mode = 1  # Turn off animation
        self.current_index = 0   # Reset to start of animation sequence
        self._notify_ui_update()
        print("Animation stopped safely")

    def reset_failure_counter(self):
        """Reset the consecutive failure counter"""
        if hasattr(self, '_consecutive_failures'):
            self._consecutive_failures = 0
            print("Failure counter reset")
        else:
            print("No failure counter to reset")

    def force_refresh_all(self):
        """Force refresh all references and validate the entire system"""
        print("Force refreshing all references...")
        
        # Reset failure counter
        self.reset_failure_counter()
        
        # Validate emitter manager
        if not self.emitter_manager or not hasattr(self.emitter_manager, 'get_emitter'):
            print("Warning: Emitter manager is not valid during force refresh")
            self.emitter = None
            self.sphere_path = None
            self._notify_ui_update()
            return
        
        # Validate stage
        if not self.stage:
            print("Warning: Stage is not valid during force refresh")
            self.emitter = None
            self.sphere_path = None
            self._notify_ui_update()
            return
        
        # Validate animation configuration
        if not self.validate_animation_config():
            print("Animation configuration validation failed")
            self.stop_animation_safely()
            return
        
        # Refresh emitter reference
        self.refresh_emitter_reference()
        
        # Validate the system
        if self.is_ready_for_animation():
            print("System validation successful")
        else:
            print("System validation failed")
            # Try to stop animation if not ready
            if self.animation_mode == 0:
                print("Stopping animation due to validation failure")
                self.stop_animation_safely()

    def validate_animation_config(self):
        """Validate the entire animation configuration"""
        print("Validating animation configuration...")
        
        try:
            # Check basic attributes
            required_attrs = ['radius_values', 'current_index', 'min_radius', 'max_radius', 'radius_step']
            for attr in required_attrs:
                if not hasattr(self, attr):
                    print(f"Missing required attribute: {attr}")
                    return False
            
            # Check radius values array
            if not self.radius_values or len(self.radius_values) == 0:
                print("Radius values array is empty or invalid")
                return False
            
            # Check current index bounds
            if self.current_index < 0 or self.current_index >= len(self.radius_values):
                print(f"Current index {self.current_index} is out of bounds [0, {len(self.radius_values)})")
                return False
            
            # Check radius range
            if self.min_radius >= self.max_radius:
                print(f"Invalid radius range: min={self.min_radius}, max={self.max_radius}")
                return False
            
            # Check radius step
            if self.radius_step <= 0:
                print(f"Invalid radius step: {self.radius_step}")
                return False
            
            print("Animation configuration validation successful")
            return True
        except Exception as e:
            print(f"Error during animation configuration validation: {e}")
            return False

    def is_ready_for_animation(self):
        """Check if the animation manager is properly configured and ready for animation"""
        if not self.emitter or not self.sphere_path:
            return False
        
        # Check if the stage is valid
        if not self.stage or not hasattr(self.stage, 'GetPrimAtPath'):
            print("Warning: Stage is not valid")
            return False
        
        # Check if the emitter manager is valid
        if not self.emitter_manager or not hasattr(self.emitter_manager, 'get_emitter'):
            print("Warning: Emitter manager is not valid")
            return False
        
        # Check if the prim exists and is valid
        try:
            sphere_prim = self.stage.GetPrimAtPath(self.sphere_path)
            if not sphere_prim or not sphere_prim.IsValid():
                return False
            
            # Check if the radius attribute exists
            radius_attribute = sphere_prim.GetAttribute("xformOp:scale")
            if not radius_attribute:
                return False
                
            return True
        except Exception:
            return False

    def toggle_animation_mode(self):
        self.animation_mode = (self.animation_mode + 1) % 2
        if self.animation_mode == 0:  # Animation turned on
            # Validate animation configuration first
            if not self.validate_animation_config():
                print("Animation configuration validation failed, turning animation off")
                self.animation_mode = 1
                self._notify_ui_update()
                return
                
            if not self.is_ready_for_animation():
                print("Warning: Animation manager not ready, attempting to refresh...")
                self.refresh_emitter_reference()
                if not self.is_ready_for_animation():
                    print("Error: Animation manager still not ready, turning animation off")
                    self.animation_mode = 1
                    self._notify_ui_update()
                    return
            print(f"Animation turned ON for {self.sphere_path}")
            # Reset failure counter when animation starts successfully
            if hasattr(self, '_consecutive_failures'):
                self._consecutive_failures = 0
        else:  # Animation turned off
            print("Animation turned OFF")
        
        # Notify UI to update
        self._notify_ui_update()

    def shutdown(self):
        try:
            # Stop animation if it's running
            if self.animation_mode == 0:
                print("Stopping animation during shutdown...")
                self.animation_mode = 1
            
            # Clean up timeline subscription
            if self._time_sub:
                self._time_sub = None
            
            # Clean up timeline interface
            if self.itimeline:
                self.itimeline = None
            
            # Clear UI callback
            self.ui_update_callback = None
            
            print("Animation Manager shutdown")
        except Exception as e:
            print(f"Error during shutdown: {e}")
