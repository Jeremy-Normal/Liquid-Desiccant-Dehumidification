import psychrolib
import math

# Initialize PsychroLib for SI units (m, kg, K, J, Pa)
psychrolib.SetUnitSystem(psychrolib.SI)

class FMEE_Stack_Designer:
    """
    Design tool for a Flat-Plate Membrane Energy Exchanger (FMEE).
    Calculates the required membrane surface area and stack geometry for 
    liquid desiccant dehumidification based on coupled heat and mass transfer.
    """
    
    def __init__(self, desiccant_type="LiCl"):
        self.type = desiccant_type
        # Physical Constants
        self.rho_air = 1.18      # Air density [kg/m^3]
        self.mu_air = 1.846e-5   # Dynamic viscosity of air [Pa·s]
        self.D_v = 2.55e-5       # Diffusivity of water vapor in air [m^2/s]
        self.Patm = 101325       # Standard atmospheric pressure [Pa]

    def _get_sol_vapor_pressure(self, T_sol, X):
        """
        Calculates equilibrium vapor pressure of the desiccant solution.
        Uses activity coefficient correlations to account for the salt's 
        affinity for water.
        """
        Psat_water = psychrolib.GetSatVapPres(T_sol)
        
        # Activity coefficient (a_w) correlations based on mass fraction (X)
        # Note: These are simplified fits for LiCl, CaCl2, and mixtures.
        if self.type == "LiCl": 
            activity = 1 - 0.54 * X - 1.5 * X**2
        elif self.type == "CaCl2": 
            activity = 1 - 0.30 * X - 0.8 * X**2
        else: # Mixed/General desiccant
            activity = 1 - 0.42 * X - 1.15 * X**2
            
        return Psat_water * activity

    def design_stack(self, m_dot_w_target, air_cfm, T_air_in, RH_air_in, 
                     T_sol_in, X_sol, L_plate=0.20, W_plate=0.15, 
                     h_gap_air=0.003, h_gap_liq=0.002):
        """
        Main simulation function.
        - m_dot_w_target: Target moisture removal rate [g/s]
        - air_cfm: Process airflow volume [ft^3/min]
        - T/RH/X: Inlet conditions for air and desiccant
        - L/W/h_gap: Physical dimensions of a single plate and channel gaps [m]
        """
        
        # --- 1. CONVERT FLOWS AND CALCULATE MASS TRANSFER ---
        V_air_m3s = air_cfm * 0.0004719  # CFM to m^3/s
        
        # Calculate Mass Transfer Coefficient (k_m) using Sherwood Number (Sh)
        # Sh = 3.66 represents fully developed laminar flow between parallel plates.
        # K_ov (Overall Coefficient) is dominated by the air-side boundary layer.
        Sh = 3.66
        k_m = (Sh * self.D_v) / (2 * h_gap_air) # [m/s]
        K_ov = k_m * self.rho_air               # [kg/(m^2·s)]

        # --- 2. THERMODYNAMIC DRIVING FORCE ---
        # Calculate inlet humidity ratio (kg_w / kg_dry_air)
        W_air_in = psychrolib.GetHumRatioFromRelHum(T_air_in, RH_air_in, self.Patm)
        
        # Calculate solution surface humidity ratio based on desiccant concentration
        Pv_sol = self._get_sol_vapor_pressure(T_sol_in, X_sol)
        W_sol_equil = 0.622 * Pv_sol / (self.Patm - Pv_sol)
        
        # Delta W is the primary potential for mass transfer (dehumidification)
        delta_W = W_air_in - W_sol_equil
        
        # Total Required Membrane Area [m^2]
        # Area = m_dot / (K_ov * Delta_W)
        total_area_req = (m_dot_w_target / 1000) / (K_ov * delta_W)

        # --- 3. STACK GEOMETRY LOGIC ---
        # Area per air channel = 2 membrane faces (Top and Bottom)
        area_per_air_channel = 2 * (L_plate * W_plate)
        num_air_channels = math.ceil(total_area_req / area_per_air_channel)
        
        # For a standard sandwich: Liquid channels = Air channels + 1
        num_liquid_channels = num_air_channels + 1
        num_membrane_sheets = 2 * num_air_channels
        
        # Total Physical Height of the active stack core [mm]
        stack_height = (num_air_channels * h_gap_air) + (num_liquid_channels * h_gap_liq)
        
        # --- 4. FLUID DYNAMICS & PRESSURE DROP ---
        # Calculate air velocity through the channel gaps
        v_air = V_air_m3s / (num_air_channels * W_plate * h_gap_air)
        
        # Reynolds Number (Re) to verify laminar flow assumption
        Re = (self.rho_air * v_air * (2 * h_gap_air)) / self.mu_air
        
        # Darcy Friction Factor (f) for parallel plates
        # If Re < 2300, flow is laminar (f = 24/Re)
        f = 24 / Re if Re < 2300 else 0.079 * Re**-0.25
        
        # Pressure drop [Pa] across the air channel length L
        dp = f * (L_plate / (2 * h_gap_air)) * (self.rho_air * v_air**2 / 2)

        return {
            "Area": total_area_req,
            "Air Channels": num_air_channels,
            "Liquid Channels": num_liquid_channels,
            "Membrane Sheets": num_membrane_sheets,
            "Stack Height (mm)": stack_height * 1000,
            "Pressure Drop (Pa)": dp,
            "Air Velocity (m/s)": v_air,
            "Reynolds Number": Re
        }

# --- UNIT TEST / BUILD CONFIGURATION ---
if __name__ == "__main__":
    designer = FMEE_Stack_Designer("LiCl")
    
    # Run simulation with design set-points
    results = designer.design_stack(
        m_dot_w_target=0.2,   # 0.2 g/s moisture removal
        air_cfm=100,          # 100 CFM process air
        T_air_in=30,          # 30°C ambient
        RH_air_in=0.7,        # 70% Humidity
        T_sol_in=18,          # Desiccant cooled to 18°C by Heat Pump
        X_sol=0.35,           # 35% LiCl concentration
        L_plate=0.20,         # 20cm Length (Flow depth)
        W_plate=0.15,         # 15cm Width (Face)
        h_gap_air=0.003,      # 3mm Air gap
        h_gap_liq=0.002       # 2mm Liquid gap
    )

    # Formal Output
    print("="*40)
    print("FMEE PROTOTYPE DESIGN SUMMARY")
    print("="*40)
    print(f"Total Membrane Area Required: {results['Area']:.3f} m²")
    print(f"Air Channel Count:            {results['Air Channels']}")
    print(f"Liquid Channel Count:         {results['Liquid Channels']}")
    print(f"Theoretical Stack Height:     {results['Stack Height (mm)']:.2f} mm")
    print("-" * 40)
    print(f"Calculated Air Velocity:      {results['Air Velocity (m/s)']:.2f} m/s")
    print(f"Air-side Pressure Drop:       {results['Pressure Drop (Pa)']:.2f} Pa")
    print(f"Flow Regime (Reynolds):       {results['Reynolds Number']:.0f}")
    print("="*40)