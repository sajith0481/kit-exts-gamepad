import omni.ui as ui
from pxr import Gf, Sdf, UsdGeom
import omni.usd


class UIComponents:
    def __init__(self, ext_id, gamepad_event_handler, sphere_material_handler, emitter_manager, animation_manager, camera_manager):
        # Validate extension ID
        if not ext_id:
            print("Error: Extension ID is not valid")
            raise ValueError("Extension ID is required")
        
        self.ext_id = ext_id
        
        # Try to get extension manager
        try:
            self.manager = omni.kit.app.get_app().get_extension_manager()
            if not self.manager:
                print("Warning: Extension manager is not available")
                self.ext_path = None
            else:
                self.ext_path = self.manager.get_extension_path(ext_id)
                if not self.ext_path:
                    print("Warning: Could not get extension path")
        except Exception as e:
            print(f"Warning: Could not get extension manager: {e}")
            self.manager = None
            self.ext_path = None
        
        # Validate required components
        if not gamepad_event_handler:
            print("Warning: Gamepad event handler is not available")
        if not sphere_material_handler:
            print("Warning: Sphere material handler is not available")
        if not emitter_manager:
            print("Warning: Emitter manager is not available")
        if not animation_manager:
            print("Warning: Animation manager is not available")
        if not camera_manager:
            print("Warning: Camera manager is not available")
        
        self.gamepad_event_handler = gamepad_event_handler
        self.sphere_material_handler = sphere_material_handler
        self.emitter_manager = emitter_manager
        self.animation_manager = animation_manager
        self.camera_manager = camera_manager
        self.emitter_field_references = []
        
        # Set the UI update callback for the animation manager
        try:
            if self.animation_manager:
                self.animation_manager.set_ui_update_callback(self.update_animation_status)
            else:
                print("Warning: Animation manager is not available")
        except Exception as e:
            print(f"Warning: Could not set UI update callback: {e}")
        
        # Set up style with fallback for missing extension path
        try:
            if self.ext_path:
                self.style = {
                    "": {"background_color": ui.color.TRANSPARENT, "image_url": f"{self.ext_path}/icons/radio_off.svg"},
                    ":checked": {"image_url": f"{self.ext_path}/icons/radio_on.svg"},
                }
            else:
                print("Warning: Extension path not available, using default style")
                self.style = {
                    "": {"background_color": ui.color.TRANSPARENT},
                    ":checked": {"background_color": ui.color.TRANSPARENT},
                }
        except Exception as e:
            print(f"Warning: Could not set up style: {e}")
            self.style = {
                "": {"background_color": ui.color.TRANSPARENT},
                ":checked": {"background_color": ui.color.TRANSPARENT},
            }
        
        self._window = ui.Window("DOVE", width=300, height=300)
        self._recreate_ui = self._window.frame

        # Create UI with error handling
        try:
            self._create_ui()
        except Exception as e:
            print(f"Error creating UI: {e}")
            # Try to create a simple error message
            try:
                with self._recreate_ui:
                    ui.Label("Error creating UI", alignment=ui.Alignment.CENTER)
            except:
                pass
        
        # Update initial animation status
        try:
            if self.animation_manager:
                self.update_animation_status()
            else:
                print("Warning: Animation manager is not available")
        except Exception as e:
            print(f"Warning: Could not update initial animation status: {e}")
        
        # Log initialization status
        try:
            print("UI Components initialized with:")
            print(f"  - Gamepad event handler: {'Available' if self.gamepad_event_handler else 'Not available'}")
            print(f"  - Sphere material handler: {'Available' if self.sphere_material_handler else 'Not available'}")
            print(f"  - Emitter manager: {'Available' if self.emitter_manager else 'Not available'}")
            print(f"  - Animation manager: {'Available' if self.animation_manager else 'Not available'}")
            print(f"  - Camera manager: {'Available' if self.camera_manager else 'Not available'}")
        except Exception as e:
            print(f"Warning: Could not log initialization status: {e}")

    def _create_ui(self):
        try:
            with self._recreate_ui:
                scroll_frame = ui.ScrollingFrame(
                    height=400,
                    horizontal_scrollbar_policy=ui.ScrollBarPolicy.SCROLLBAR_ALWAYS_OFF,
                    vertical_scrollbar_policy=ui.ScrollBarPolicy.SCROLLBAR_ALWAYS_ON
                    )
                with scroll_frame:
                    with ui.VStack():
                        # Only create UI components if the required managers are available
                        if self.gamepad_event_handler:
                            self._create_mode_selection_ui()
                        else:
                            ui.Label("Gamepad mode selection not available", alignment=ui.Alignment.CENTER)
                        
                        if self.animation_manager:
                            self._create_animation_mode_selection_ui()
                        else:
                            ui.Label("Animation mode selection not available", alignment=ui.Alignment.CENTER)
                        
                        if self.camera_manager:
                            self._create_camera_mode_selection_ui()
                        else:
                            ui.Label("Camera mode selection not available", alignment=ui.Alignment.CENTER)
                        
                        if self.emitter_manager:
                            self._create_coordinate_inputs_ui()
                            ui.Spacer(height=30)
                            ui.Button(
                                "Add New Emitter",
                                clicked_fn=self.add_new_emitter,
                                alignment=ui.Alignment.CENTER,
                                height=30,
                                )
                        else:
                            ui.Label("Emitter management not available", alignment=ui.Alignment.CENTER)
        except Exception as e:
            print(f"Error creating main UI: {e}")
            # Try to create a simple error message
            try:
                with self._recreate_ui:
                    ui.Label("Error creating UI", alignment=ui.Alignment.CENTER)
            except:
                pass

    def _create_mode_selection_ui(self):
        try:
            collection = ui.RadioCollection()
            with ui.HStack(style=self.style, height=20):
                for button_label in ["FPS Mode", "Mode 2"]:
                    ui.RadioButton(radio_collection=collection,
                                   clicked_fn=self.gamepad_event_handler.toggle_gamepad_mode if self.gamepad_event_handler else lambda: None,
                                   width=40,
                                   height=30)
                    ui.Label(f"{button_label}", name="text")
            self.collection = collection
        except Exception as e:
            print(f"Error creating mode selection UI: {e}")

    def _create_animation_mode_selection_ui(self):
        try:
            collection = ui.RadioCollection()
            with ui.HStack(style=self.style, height=20):
                for button_label in ["Animation Off", "Animation On"]:
                    ui.RadioButton(radio_collection=collection,
                                   clicked_fn=self.animation_manager.toggle_animation_mode if self.animation_manager else lambda: None,
                                   width=40,
                                   height=30)
                    ui.Label(f"{button_label}", name="text")
            
            # Add status label
            with ui.HStack(height=20):
                ui.Label("Status:", width=60)
                self.animation_status_label = ui.Label("Ready", name="animation_status")
            
            # Add reinitialize button
            with ui.HStack(height=20):
                ui.Button("Reinitialize Animation", clicked_fn=self.animation_manager.reinitialize if self.animation_manager else lambda: None, height=20)
            
            # Add debug button
            with ui.HStack(height=20):
                ui.Button("Debug Status", clicked_fn=self.show_debug_status, height=20)
            
            # Add safety stop button
            with ui.HStack(height=20):
                ui.Button("Safety Stop", clicked_fn=self.animation_manager.stop_animation_safely if self.animation_manager else lambda: None, height=20)
            
            # Add reset failure counter button
            with ui.HStack(height=20):
                ui.Button("Reset Failures", clicked_fn=self.animation_manager.reset_failure_counter if self.animation_manager else lambda: None, height=20)
            
            # Add force refresh button
            with ui.HStack(height=20):
                ui.Button("Force Refresh", clicked_fn=self.animation_manager.force_refresh_all if self.animation_manager else lambda: None, height=20)
            
            # Add validation button
            with ui.HStack(height=20):
                ui.Button("Validate Config", clicked_fn=self.animation_manager.validate_animation_config if self.animation_manager else lambda: None, height=20)
            
            self.collection = collection
        except Exception as e:
            print(f"Error creating animation mode selection UI: {e}")

    def update_animation_status(self):
        """Update the animation status label"""
        try:
            if not self.animation_manager:
                if hasattr(self, 'animation_status_label'):
                    self.animation_status_label.text = "No Animation Manager"
                return
                
            if hasattr(self, 'animation_status_label'):
                if self.animation_manager.animation_mode == 0:  # Animation on
                    if self.animation_manager.is_ready_for_animation():
                        status = f"Animating: {self.animation_manager.emitter['display_name'] if self.animation_manager.emitter else 'Unknown'}"
                    else:
                        status = "Error: Not ready"
                else:  # Animation off
                    status = "Ready"
                
                self.animation_status_label.text = status
        except Exception as e:
            print(f"Error updating animation status: {e}")
            # Try to set a safe status
            try:
                if hasattr(self, 'animation_status_label'):
                    self.animation_status_label.text = "Error"
            except:
                pass

    def show_debug_status(self):
        """Show detailed debug information about the animation manager"""
        try:
            if not self.animation_manager:
                print("Animation manager is not available")
                return
                
            status = self.animation_manager.get_status_info()
            print("=== Animation Manager Debug Status ===")
            for key, value in status.items():
                print(f"{key}: {value}")
            print("=====================================")
            
            # Also update the UI status
            self.update_animation_status()
        except Exception as e:
            print(f"Error showing debug status: {e}")
            # Try to show basic error info
            try:
                print(f"Animation manager type: {type(self.animation_manager)}")
                print(f"Animation manager has get_status_info: {hasattr(self.animation_manager, 'get_status_info') if self.animation_manager else False}")
            except:
                print("Could not get any debug information")

    def _create_camera_mode_selection_ui(self):
        try:
            collection = ui.RadioCollection()
            with ui.HStack(style=self.style, height=20):
                for button_label in ["FPV Camera Off", "FPV Camera On"]:
                    ui.RadioButton(radio_collection=collection,
                                   clicked_fn=self.camera_manager.toggle_camera_mode if self.camera_manager else lambda: None,
                                   width=40,
                                   height=30)
                    ui.Label(f"{button_label}", name="text")
            self.collection = collection
        except Exception as e:
            print(f"Error creating camera mode selection UI: {e}")

    def _create_coordinate_inputs_ui(self):
        try:
            if not self.emitter_manager:
                ui.Label("Emitter manager not available", alignment=ui.Alignment.CENTER)
                return
                
            ui.Label("Emitter Table", alignment=ui.Alignment.CENTER)
            with ui.VGrid(column_count=7, row_spacing=3, column_spacing=5):
                # header row
                ui.Label("Name")
                ui.Label("Latitude")
                ui.Label("Longitude")
                ui.Label("Height")
                ui.Label("Radius")
                ui.Label("Update")
                ui.Label("Delete")
                # Dynamically create rows for each emitter
                self.emitter_field_references.clear()
                for i, emitter in enumerate(self.emitter_manager.get_emitters()):
                    field_references = {
                        'name_field': ui.StringField(name=f"emitter_name_{i}"),
                        'latitude_field': ui.FloatField(),
                        'longitude_field': ui.FloatField(),
                        'height_field': ui.FloatField(),
                        'radius_field': ui.FloatField()
                    }

                    # Set initial values for each field
                    field_references['name_field'].model.set_value(emitter['display_name'])
                    field_references['latitude_field'].model.set_value(emitter['latitude'])
                    field_references['longitude_field'].model.set_value(emitter['longitude'])
                    field_references['height_field'].model.set_value(emitter['height'])
                    field_references['radius_field'].model.set_value(emitter['radius'])

                    self.emitter_field_references.append(field_references)

                    # Update button
                    ui.Button("Update", clicked_fn=lambda x=i: self.handle_update_emitter(x))

                    # Delete button
                    ui.Button("Delete", clicked_fn=lambda x=i: self.handle_delete_emitter(x))
        except Exception as e:
            print(f"Error creating coordinate inputs UI: {e}")
            # Create a simple error message
            try:
                ui.Label("Error creating emitter table", alignment=ui.Alignment.CENTER)
            except:
                pass

    def handle_update_emitter(self, index):
        try:
            if not self.emitter_manager:
                print("Error: Emitter manager is not available")
                return
                
            field_references = self.emitter_field_references[index]

            name = field_references['name_field'].model.get_value_as_string()
            latitude = field_references['latitude_field'].model.get_value_as_float()
            longitude = field_references['longitude_field'].model.get_value_as_float()
            height = field_references['height_field'].model.get_value_as_float()
            radius = field_references['radius_field'].model.get_value_as_float()

            self.emitter_manager.update_emitter(index, name, latitude, longitude, height, radius)
            updated_emitter = self.emitter_manager.get_emitters()[index]
            
            if self.sphere_material_handler:
                self.sphere_material_handler.create_or_update_sphere(updated_emitter)
            else:
                print("Warning: Sphere material handler is not available")
            
            # Refresh animation manager's emitter reference if this is emitter 2
            try:
                if self.animation_manager and index == 2:
                    self.animation_manager.refresh_emitter_reference()
                elif not self.animation_manager:
                    print("Warning: Animation manager is not available")
            except Exception as e:
                print(f"Warning: Could not refresh animation manager: {e}")
            
            # Update animation status
            try:
                self.update_animation_status()
            except Exception as e:
                print(f"Warning: Could not update animation status: {e}")
        except Exception as e:
            print(f"Error updating emitter {index}: {e}")

    def handle_delete_emitter(self, index):
        try:
            if not self.emitter_manager:
                print("Error: Emitter manager is not available")
                return
                
            if index < len(self.emitter_manager.get_emitters()):
                # Retrieve the emitter to be deleted
                emitter_to_delete = self.emitter_manager.get_emitters()[index]
                self.emitter_manager.delete_emitter(index)
                
                if self.sphere_material_handler:
                    self.sphere_material_handler.delete_sphere(emitter_to_delete['prim_name'])
                else:
                    print("Warning: Sphere material handler is not available")
                    
                del self.emitter_field_references[index]
                
                # Refresh animation manager's emitter reference if emitter 2 was deleted or if indices shifted
                try:
                    if self.animation_manager and index <= 2:
                        self.animation_manager.refresh_emitter_reference()
                    elif not self.animation_manager:
                        print("Warning: Animation manager is not available")
                except Exception as e:
                    print(f"Warning: Could not refresh animation manager: {e}")
                    
                self._create_coordinate_inputs_ui()
                
                # Update animation status
                try:
                    self.update_animation_status()
                except Exception as e:
                    print(f"Warning: Could not update animation status: {e}")
            else:
                print("Emitter index out of range")
        except Exception as e:
            print(f"Error deleting emitter {index}: {e}")

    def add_new_emitter(self):
        try:
            if not self.emitter_manager:
                print("Error: Emitter manager is not available")
                return
                
            default_values = {
                "name": "default",
                "latitude": 0.0,
                "longitude": 0.0,
                "height": 0.0,
                "radius": 0.0
            }

            self.emitter_manager.add_emitter(**default_values)
            
            # Refresh animation manager's emitter reference in case indices shifted
            try:
                if self.animation_manager:
                    self.animation_manager.refresh_emitter_reference()
                else:
                    print("Warning: Animation manager is not available")
            except Exception as e:
                print(f"Warning: Could not refresh animation manager: {e}")
            
            self._create_ui()
            
            # Update animation status
            try:
                self.update_animation_status()
            except Exception as e:
                print(f"Warning: Could not update animation status: {e}")
        except Exception as e:
            print(f"Error adding new emitter: {e}")

    def shutdown(self):
        try:
            if hasattr(self, '_window') and self._window:
                self._window.destroy()
                self._window = None
        except Exception as e:
            print(f"Error during UI shutdown: {e}")
