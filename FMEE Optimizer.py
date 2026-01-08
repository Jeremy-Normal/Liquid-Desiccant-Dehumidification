import psychrolib
import math

# Setup PsychroLib
psychrolib.SetUnitSystem(psychrolib.SI)

class FMEE_Stack_Designer:
    def __init__(self, desiccant_type="LiCl"):
        self.type = desiccant_type
        self.rho_air = 1.18
        self.mu_air = 1.846e-5
        self.D_v = 2.55e-5
        self.Patm = 101325

    def get_sol_vapor_pressure(self, T_sol, X):
        Psat_water = psychrolib.GetSatVapPres(T_sol)
        # Simplified activity coefficient logic
        if self.type == "LiCl": activity = 1 - 0.54 * X - 1.5 * X**2
        elif self.type == "CaCl2": activity = 1 - 0.30 * X - 0.8 * X**2
        else: activity = 1 - 0.42 * X - 1.15 * X**2
        return Psat_water * activity

    def design_stack(self, m_dot_w_target, air_cfm, T_air_in, RH_air_in, T_sol_in, X_sol, 
                     L_plate=0.25, W_plate=0.20, h_gap_air=0.003, h_gap_liq=0.002):
        
        # 1. Calculate Required Area (Physics)
        V_air_m3s = air_cfm * 0.0004719
        # Assuming we aim for ~2 m/s air velocity for efficiency
        # This helps us estimate the K_overall
        Sh = 3.66
        k_m = (Sh * self.D_v) / (2 * h_gap_air)
        K_ov = k_m * self.rho_air

        W_air_in = psychrolib.GetHumRatioFromRelHum(T_air_in, RH_air_in, self.Patm)
        Pv_sol = self.get_sol_vapor_pressure(T_sol_in, X_sol)
        W_sol_equil = 0.622 * Pv_sol / (self.Patm - Pv_sol)
        delta_W = W_air_in - W_sol_equil
        
        total_area_req = (m_dot_w_target / 1000) / (K_ov * delta_W)

        # 2. STACKING LOGIC
        # Area per membrane sheet = L * W
        # Each air channel is sandwiched by TWO membrane faces
        area_per_air_channel = 2 * (L_plate * W_plate)
        num_air_channels = math.ceil(total_area_req / area_per_air_channel)
        
        # A standard stack has N air channels and N+1 liquid channels
        num_liquid_channels = num_air_channels + 1
        num_membrane_sheets = 2 * num_air_channels
        
        # 3. Physical Dimensions
        stack_height = (num_air_channels * h_gap_air) + (num_liquid_channels * h_gap_liq)
        
        # 4. Pressure Drop
        v_air = V_air_m3s / (num_air_channels * W_plate * h_gap_air)
        Re = (self.rho_air * v_air * (2 * h_gap_air)) / self.mu_air
        f = 24 / Re if Re < 2300 else 0.079 * Re**-0.25
        dp = f * (L_plate / (2 * h_gap_air)) * (self.rho_air * v_air**2 / 2)

        return {
            "Area": total_area_req,
            "Air Channels": num_air_channels,
            "Liquid Channels": num_liquid_channels,
            "Membrane Sheets": num_membrane_sheets,
            "Stack Height (mm)": stack_height * 1000,
            "Pressure Drop (Pa)": dp,
            "Air Velocity (m/s)": v_air
        }

# --- BUILD CONFIGURATION ---
designer = FMEE_Stack_Designer("LiCl")
results = designer.design_stack(
    m_dot_w_target=0.2, 
    air_cfm=100, 
    T_air_in=30, 
    RH_air_in=0.7, 
    T_sol_in=18, 
    X_sol=0.35,
    L_plate=0.25,  # 25cm Deep (Air flow direction)
    W_plate=0.20,  # 20cm Wide
    h_gap_air=0.003,
    h_gap_liq=0.002
)

print(f"Total Area Required: {results['Area']:.2f} m²")
print(f"Number of Air Channels: {results['Air Channels']}")
print(f"Number of Liquid Channels: {results['Liquid Channels']}")
print(f"Total Stack Height: {results['Stack Height (mm)']:.1f} mm")
print(f"Air-side Pressure Drop: {results['Pressure Drop (Pa)']:.2f} Pa")