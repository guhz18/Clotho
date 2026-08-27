# -*- coding: utf-8 -*-
"""
clotho_gui_allinone.py

This is a single-file, all-in-one build of the Clotho ARPES
matrix-element simulation GUI.  It merges:

  * Core physics modules:  light, orbital, integral, matrixElement,
                            arpes, Clotho
  * clotho_gui/shared:     paths, config, events, models
  * clotho_gui/utils:      json_handler, mesh_loader,
                            spectral_loader, regrid
  * clotho_gui/module_guis: base_module, intensity, self_energy,
                            tight_binding, tb_spectral, spectral,
                            fitting, fitting_gui, tb_gui,
                            simulation, measurement_manager,
                            external_file_generator, playground_3d,
                            postprocess
  * clotho_gui/main_gui:   entry point + window launcher

Run it with:

    python clotho_gui_allinone.py

No other source files are required.  The external-data JSON lives
in ``clotho_gui/data/measurements_config.json`` and is created on
first run.
"""
from __future__ import annotations

import os
import sys
import types

# Make sure the directory of this file is on sys.path so that
# any ``from light import light`` / ``from clotho_gui.shared...``
# style imports inside the body resolve correctly.
_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)


# ------------------------------------------------------------------
# Proxy-module shim
#
# The merged file body still contains a few hundred ``from
# shared.X import Y`` / ``from utils.X import Y`` / ``from
# module_guis.X import Y`` / ``from clotho_gui.X import Y``
# statements — both at the top of class bodies and inside
# methods.  In the original package layout those resolve to
# sibling modules; in the merged file the targets are defined
# in *this* module's globals, but they may not exist yet at the
# point of import (because the class body that triggers the
# import runs before the rest of the body has executed).
#
# To make those imports keep working we install proxy modules
# in ``sys.modules`` whose ``__getattr__`` lazily looks up
# names in *this* module's globals (via ``sys.modules[__name__]``
# — by the time any import statement runs, the merged module
# is already registered in ``sys.modules`` even though its
# body is still executing).
# ------------------------------------------------------------------
class _MergedProxy(types.ModuleType):
    """A sys.modules stub that lazily delegates attribute
    lookups to the merged module's globals.
    """

    def __init__(self, name: str, sub_names: tuple = ()):
        super().__init__(name)
        self.__dict__["__merged_proxy__"] = True
        # Names that this proxy should treat as sub-package
        # aliases — when ``shared.paths`` is asked for
        # ``EventType`` for example, the proxy first checks
        # whether the merged module already has a top-level
        # binding, and if not, returns another proxy for the
        # sub-module path.
        self.__dict__["__sub_names__"] = sub_names

    def __getattr__(self, attr: str):
        # 1.  If the merged module already has a binding for
        #     this attribute, return it.  This handles
        #     ``shared.EventType`` -> real EventType class.
        merged = sys.modules.get(__name__)
        if merged is not None and hasattr(merged, attr):
            return getattr(merged, attr)
        # 2.  Otherwise, if the attribute is a known
        #     sub-package, return a proxy for the longer
        #     dotted path.  This handles
        #     ``shared.paths`` -> ``_MergedProxy('shared.paths')``.
        full_name = f"{self.__name__}.{attr}"
        if full_name in __known_proxy_paths__:
            return sys.modules[full_name]
        # 3.  Last resort: re-check the merged module one
        #     more time, in case it was added between the
        #     earlier check and now (concurrent imports in
        #     different threads).
        if merged is not None and hasattr(merged, attr):
            return getattr(merged, attr)
        raise AttributeError(
            f"merged proxy {self.__name__!r} has no attribute {attr!r}"
        )

    def __dir__(self):
        merged = sys.modules.get(__name__)
        names = []
        if merged is not None:
            names.extend(
                n for n in dir(merged) if not n.startswith("_")
            )
        names.extend(self.__dict__["__sub_names__"])
        return sorted(set(names))


# Map of every proxy module name -> tuple of known
# sub-package aliases that ``__getattr__`` should delegate to
# instead of raising AttributeError.
_PROXY_TREE = {
    "shared": ("config", "events", "models", "paths"),
    "shared.config": (),
    "shared.events": (),
    "shared.models": (),
    "shared.paths": (),
    "utils": ("json_handler", "mesh_loader", "regrid", "spectral_loader"),
    "utils.json_handler": (),
    "utils.mesh_loader": (),
    "utils.regrid": (),
    "utils.spectral_loader": (),
    "module_guis": (
        "base_module", "intensity", "spectral", "self_energy",
        "tight_binding", "tb_spectral", "fitting", "fitting_gui",
        "tb_gui", "simulation", "measurement_manager",
        "external_file_generator", "playground_3d", "postprocess",
        # Top-level physics modules are also proxied so that
        # `import module_guis.arpes as X` works when the
        # merged file is run from a directory that does not
        # contain a real `arpes.py`.
        "arpes", "light", "matrixElement", "orbital",
        "integral", "Clotho",
    ),
    "module_guis.base_module": (),
    "module_guis.intensity": (),
    "module_guis.spectral": (),
    "module_guis.self_energy": (),
    "module_guis.tight_binding": (),
    "module_guis.tb_spectral": (),
    "module_guis.fitting": (),
    "module_guis.fitting_gui": (),
    "module_guis.tb_gui": (),
    "module_guis.simulation": (),
    "module_guis.measurement_manager": (),
    "module_guis.external_file_generator": (),
    "module_guis.playground_3d": (),
    "module_guis.postprocess": (),
    "module_guis.arpes": (),
    "module_guis.light": (),
    "module_guis.matrixElement": (),
    "module_guis.orbital": (),
    "module_guis.integral": (),
    "module_guis.Clotho": (),
    "clotho_gui": ("shared", "utils", "module_guis"),
    "clotho_gui.shared": ("config", "events", "models", "paths"),
    "clotho_gui.shared.config": (),
    "clotho_gui.shared.events": (),
    "clotho_gui.shared.models": (),
    "clotho_gui.shared.paths": (),
    "clotho_gui.utils": (
        "json_handler", "mesh_loader", "regrid", "spectral_loader",
    ),
    "clotho_gui.utils.json_handler": (),
    "clotho_gui.utils.mesh_loader": (),
    "clotho_gui.utils.regrid": (),
    "clotho_gui.utils.spectral_loader": (),
    "clotho_gui.module_guis": (
        "base_module", "intensity", "spectral", "self_energy",
        "tight_binding", "tb_spectral", "fitting", "fitting_gui",
        "tb_gui", "simulation", "measurement_manager",
        "external_file_generator", "playground_3d", "postprocess",
        "arpes", "light", "matrixElement", "orbital",
        "integral", "Clotho",
    ),
    "clotho_gui.module_guis.base_module": (),
    "clotho_gui.module_guis.intensity": (),
    "clotho_gui.module_guis.spectral": (),
    "clotho_gui.module_guis.self_energy": (),
    "clotho_gui.module_guis.tight_binding": (),
    "clotho_gui.module_guis.tb_spectral": (),
    "clotho_gui.module_guis.fitting": (),
    "clotho_gui.module_guis.fitting_gui": (),
    "clotho_gui.module_guis.tb_gui": (),
    "clotho_gui.module_guis.simulation": (),
    "clotho_gui.module_guis.measurement_manager": (),
    "clotho_gui.module_guis.external_file_generator": (),
    "clotho_gui.module_guis.playground_3d": (),
    "clotho_gui.module_guis.postprocess": (),
    "clotho_gui.module_guis.arpes": (),
    "clotho_gui.module_guis.light": (),
    "clotho_gui.module_guis.matrixElement": (),
    "clotho_gui.module_guis.orbital": (),
    "clotho_gui.module_guis.integral": (),
    "clotho_gui.module_guis.Clotho": (),
}
__known_proxy_paths__ = frozenset(_PROXY_TREE.keys())

# Pre-install proxy modules for every clotho_gui sub-package
# name.  ``import shared.events`` (for example) will return
# this proxy; the subsequent attribute access
# ``.EventType`` will then look up the real class.
for _proxy_name, _sub_names in _PROXY_TREE.items():
    if _proxy_name not in sys.modules:
        sys.modules[_proxy_name] = _MergedProxy(
            _proxy_name, sub_names=_sub_names
        )

# ---- Auto-collected imports ----
from abc import ABC, abstractmethod
from dataclasses import asdict
from dataclasses import dataclass
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum, auto
from math import factorial
from matplotlib.animation import FuncAnimation
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure
from mpl_toolkits.mplot3d import Axes3D
from multiprocessing import Pool
from scipy.integrate import quad
from scipy.optimize import minimize, least_squares  # noqa: E402
from scipy.spatial import KDTree
from scipy.special import sph_harm_y, factorial, gegenbauer
from tkinter import ttk
from tkinter import ttk, filedialog, messagebox
from tkinter import ttk, messagebox, filedialog
from typing import Any, Callable, Dict, List
from typing import Callable, Dict, List
from typing import Dict, List, Optional, Sequence, Tuple
from typing import Dict, Optional
from typing import Dict, Optional, Sequence, Tuple
from typing import List, Dict, Any
from typing import List, Optional, Tuple
from typing import List, Tuple, Optional
from typing import List, Tuple, Optional, Sequence, Dict, Any
from typing import Optional, Dict, Any, List
from typing import Optional, Dict, Any, List, Tuple
from typing import Optional, Tuple
from typing import Sequence
from typing import Sequence, Optional
import customtkinter as ctk
import datetime
import json
import linecache
import matplotlib
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import os
import scipy.special as sc
import sys
import sys, time
import threading
import time
import tkinter as tk

# ---- Merged file bodies ----

# ============================================================================
# 01/32  light.py
# ============================================================================

# Created on Sun Mar 2 14:38:45 2025

# Author: Hongze Gu
# Discription: When we rotate the sample to cover some k area, we rotate the light relative to electron wave function of the sample.


# The MIT License (MIT)

# Copyright © 2025 Hongze Gu, email guhongze@163.com 

# Permission is hereby granted, free of charge, to any person obtaining a copy of this software 
# and associated documentation files (the “Software”), to deal in the Software without 
# restriction, including without limitation the rights to use, copy, modify, merge, publish, 
# distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the 
# Software is furnished to do so, subject to the following conditions:

# The above copyright notice and this permission notice shall be included in all copies or 
# substantial portions of the Software.

# THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING 
# BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND 
# NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, 
# DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING 
# FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.


import numpy as np

class light:
    '''
    A class to define the light and sample geometry in ARPES experiments.
    To define the light and sample geometry, we need 3 angles for light direction, 3 angles for sample rotation, and 2 parameters for light polarization.
    We also need to define the slit direction of the analyzer, which is related to the light polarization.
    The lab frame is fixed, while the sample frame is rotated with the sample.
    In the lab frame, we can easily compare the virtual setup with the real experimental setup.
    In the sample frame, we can easily calculate the matrix element with the orbital functions.
    At the beginning, lab frame L(x, y, z) and sample frame L'(x', y', z') have the relation of x'||-x, y'||z, z'||y. 
    The vectors in the lab frame can be transformed to the sample frame with the rotation matrix R = Rz(phi)Rx(theta)Ry(omega)Rx(90°)Ry(180°), where omega, theta, phi are the sample rotation angles in the rules of right hand rules with units of `degrees`.
    r' = R r
    
    For a vector w in the frame L, we need a T matrix,
    (x y z) w = (x' y' z') T w
    where T_ij = ri·(R rj)
    So the vector in the sample frame w' = T w.
    Notice that the vectors below are all in the lab frame unless otherwise specified.

    Attributes
    -------
    - light_azimuth: Light azimuth angle in degrees. Default is 0.0.
    - light_elevation: Light elevation angle in degrees. Default is 0.0.
    - light_roll: Light roll angle in degrees. Default is 0.0.
    - slit: Slit direction, 'x' or 'y'. Default is 'x
    - omega: Sample rotation omega angle in degrees. Default is 0.0.
    - theta: Sample rotation theta angle in degrees. Default is 0.0.
    - phi: Sample rotation phi angle in degrees. Default is 0.0.
    - light_polType: Light polarization type, 'P', 'S', 'CL', 'CR', 'EP', 'UP', 'Iso'. Default is 'P'.
    - Pol_Chi: Elliptically polarized light, the angle between major axis and z-axis in degrees. Default is 45.0.
    - Pol_delta: Elliptically polarized light, the phase difference between z and x component in degrees. Default is 90.0.
    - light_PropDir: Light propagation direction vector in lab frame, default is along -y direction.

    Methods
    -------
    '''
    def __init__(self, hv=6.994, light_azimuth=-45.0, light_elevation=0.0, light_roll=0.0, slit='x', omega=0.0, theta=0.0, phi=0.0, light_polType='P', Pol_Chi=45.0, Pol_delta=90.0):
        self.hv = None                          # Photon energy in eV
        self.wavelength = None                  # Wavelength in Angstrom
        
        self.light_azimuth = None               # Light azimuth angle in degrees
        self.light_elevation = None             # Light elevation angle in degrees
        self.light_roll = None                  # Light roll angle in degrees
        
        self.slit = slit                        # Slit direction, 'x' or 'y'
        
        self.omega = None                       # Sample rotation omega angle in degrees
        self.theta = None                       # Sample rotation theta angle in degrees
        self.phi = None                         # Sample rotation phi angle in degrees
        
        self.light_polType = None               # Light polarization type, 'P', 'S', 'CL', 'CR', 'EP', 'UP', 'Iso'
        self.Pol_Chi = None                     # Elliptically polarized light, the angle between major axis and z-axis in degrees
        self.Pol_delta = None                   # Elliptically polarized light, the phase difference between z and x component in degrees
        
        self.polarRotateLight = False           # 2D mode of light rotation
        self.light_PropDir = np.array([0,0,0])  # Light propagation direction vector in lab frame, default is along -y direction: np.array([0.0,-1.0,0.0])
        self.light_PropDir_sample = None        # Light propagation direction vector in sample frame
        
        self.R = None                           # Rotation matrix from lab frame to sample frame
        self.Rsample = None                     # Rotation matrix for sample in the lab frame
        self.T = None                           # Transformation matrix from lab frame to sample frame
        
        self.light_PolVec = np.array([0,0,0])   # Light polarization vector in lab frame
        self.light_PolVec_sample = None         # Light polarization vector in sample frame

        self.modify_sampleRotation(omega, theta, phi) # Generate R, Rsample, T, light_PolVec_sample, light_PropDir_sample
        self.modify_light(hv, slit, light_polType, Pol_Chi, Pol_delta, light_roll, light_elevation, light_azimuth) # Generate light_PolVec, light_PropDir
        self.convertPhotonEnergy2WaveLength() # Generate wavelength
        
        

    def modify_light(self, hv=None, slit=None, light_polType=None, Pol_Chi=None, Pol_delta=None, light_roll=None, light_elevation=None, light_azimuth=None):
        '''
        Update the light parameters.
        '''
        modify_flag = False
        if hv != None:
            self.hv = hv
            modify_flag = True
        if slit != None:
            self.slit = slit
            modify_flag = True
        if light_polType != None:
            self.light_polType = light_polType
            modify_flag = True
        if Pol_Chi != None:
            self.Pol_Chi = Pol_Chi
            modify_flag = True
        if Pol_delta != None:
            self.Pol_delta = Pol_delta
            modify_flag = True
        if light_azimuth != None:
            self.light_azimuth = light_azimuth
            modify_flag = True
        if light_elevation != None:
            self.light_elevation = light_elevation
            modify_flag = True
        if light_roll != None:
            self.light_roll = light_roll
            modify_flag = True

        if modify_flag:
            self.gen_PolVec() # Update the light polarization vector and propagation direction
            self.update_light_in_sampleFrame() # Update the light polarization vector and propagation direction in sample frame
            self.convertPhotonEnergy2WaveLength() # Update the wavelength


    def modify_sampleRotation(self, omega=None, theta=None, phi=None):
        '''
        Update the sample rotation angles.

        Parameters
        -------
        - omega: Sample rotation omega angle in degrees.
        - theta: Sample rotation theta angle in degrees.
        - phi: Sample rotation phi angle in degrees.
        '''
        if omega != None:
            self.omega = omega
        if theta != None:
            self.theta = theta
        if phi != None:
            self.phi = phi

        if (omega != None) or (theta != None) or (phi != None):
            self.gen_Rsample_matrix() # Update the sample rotation matrix
            self.gen_Rmatrix()        # Update the rotation matrix from lab frame to sample frame
            self.gen_Tmatrix()        # Update the transformation matrix from lab frame to sample frame
            self.update_light_in_sampleFrame() # Update the light polarization vector and propagation direction in sample frame
            
    def update_light_in_sampleFrame(self):
        '''
        Update the light polarization vector and propagation direction in sample frame.'''       
        self.light_PolVec_sample = self.labFrame2sampleFrame(self.light_PolVec) # Update the light polarization vector in sample frame
        self.light_PropDir_sample = self.labFrame2sampleFrame(self.light_PropDir) # Update the light propagation direction in sample frame



    def convertPhotonEnergy2WaveLength(self, hv = None):
        '''
        Convert photon energy in eV to wavelength in Angstrom.

        Returns
        -------
        - wavelength: Wavelength in Angstrom.

        Examples
        --------
        >>> convertPhotonEnergy2WaveLength(21.2)
        584.831124681533
        '''
        if hv != None:
            self.hv = hv
        h = 4.1356676969e-15  # Planck constant in eV*s
        c = 299792458e10     # Speed of light in Angstrom/s
        self.wavelength = h*c/self.hv

        

    def realRotation3D_matrix(self, axis, angle):
        '''
        Generate the real space rotation matrix with right hand rules.
        
        Parameters
        -------
        - axis: Along axis 'X' ('x' or 'theta'), 'Y' ('y' or 'omega') or 'Z' ('z' or 'phi') to rotate. 
        - angle: Rotatation angles in the unit of `degrees`.

        Returns
        -------
        - Rmat: A 3x3 shape numpy array with all `real` number.

        Examples
        --------
        >>> phi = 60
        >>> realRotation3D_matrix('phi',phi)
        array([[cos(60),   sin(60),  0.],
            [-sin(60),  cos(60),  0.],
            [0.,        0.,       1.]])
        '''
        A = np.radians(angle)
        RMat = np.identity(3)
        cosA = np.cos(A)
        sinA = np.sin(A)
        if axis in ['X','x','theta']:
            RMat[1,1] = cosA
            RMat[2,1] = sinA
            RMat[1,2] = -sinA
            RMat[2,2] = cosA
        if axis in ['Y','y','omega']:
            RMat[0,0] = cosA
            RMat[2,0] = -sinA
            RMat[0,2] = sinA
            RMat[2,2] = cosA
        if axis in ['Z','z','phi']:
            RMat[0,0] = cosA
            RMat[1,0] = sinA
            RMat[0,1] = -sinA
            RMat[1,1] = cosA
        return RMat



    def gen_Tmatrix(self):
        '''
        Generate the Transformation matrix for vector in the different reference frame.
        Frame L (x y z) --> L' (x' y' z'), 
        Given rotation matrix R, we got R(x y z) = (x' y' z')
        Then for a vector w in the frame L, we need a T matrix,
        (x y z) w = (x' y' z') T w
        where T_ij = ri·(R rj)

        Parameters
        ----------
        - R: numpy array, must with the same rows and colums. rotation matrix for generation of T.

        Returns
        -------
        - TMat: numpy array, the corresponding transformation matrix of R.

        Examples
        --------
        >>> gen_Tmatrix(realRotation3D_matrix('x',60))
        [[ 1.         0.         0.       ]
        [ 0.         0.5        0.8660254]
        [ 0.        -0.8660254  0.5      ]]
        >>> realRotation3D_matrix('x',-60)
        [[ 1.         0.         0.       ]
        [ 0.         0.5        0.8660254]
        [ 0.        -0.8660254  0.5      ]]
        '''
        dim = 3
        TMat = np.zeros((dim,dim))
        L = np.identity(dim)
        for i in range(dim):
            for j in range(dim):
                TMat[i,j] = np.inner(L[j],self.R @ L[i])

        self.T = TMat

    def gen_Rmatrix(self):
        '''
        Generate the rotation matrix R from lab frame to sample frame.
        R = Rz(phi)Rx(theta)Ry(omega)Rx(90°)Ry(180°)

        Returns
        -------
        - R: A 3x3 shape numpy array with all `real` number.

        Examples
        --------
        >>> make_Rmatrix()
        array([[ 0.5,       -0.70710678,  0.5      ],
               [ 0.8660254,  0.35355339, -0.35355339],
               [ 0.,         0.61237244,  0.61237244]])
        '''
        self.R = self.realRotation3D_matrix('phi',self.phi) @ self.realRotation3D_matrix('theta',self.theta) @ self.realRotation3D_matrix('omega',self.omega) @ self.realRotation3D_matrix('x',90) @ self.realRotation3D_matrix('y',180)

    
    def gen_Rsample_matrix(self):
        '''
        Generate the rotation matrix Rsample for sample in the lab frame.
        R = Rz(phi)Rx(theta)Ry(omega)

        Returns
        -------
        - Rsample: A 3x3 shape numpy array with all `real` number.

        Examples
        --------
        >>> make_Rsample_matrix()
        array([[ 0.5,       -0.70710678,  0.5      ],
               [ 0.8660254,  0.35355339, -0.35355339],
               [ 0.,         0.61237244,  0.61237244]])
        '''
        self.Rsample = self.realRotation3D_matrix('phi',self.phi) @ self.realRotation3D_matrix('theta',self.theta) @ self.realRotation3D_matrix('omega',self.omega)


    def update_Tmatrix(self):
        '''
        Update the transformation matrix T from lab frame to sample frame.
        T_ij = ri·(R rj)
        '''
        if self.R_flag == False:
            self.make_Rmatrix()
        self.T = self.gen_Tmatrix(self.R)
        self.T_flag = True


    def labFrame2sampleFrame(self, vec):
        '''
        Transform a vector from lab frame to sample frame.

        Parameters
        -------
        - vec: Input vector in lab frame.

        Returns
        -------
        - vec_sample: The corresponding vector in sample frame.

        Examples
        --------
        >>> labFrame2sampleFrame([1,0,0])
        array([1., 0., 0.])
        '''
        vec_sample =self.T @ vec
        return vec_sample

    def gen_PolVec(self):
        '''
        Generate the light polarization vectors.

        Parameters
        -------
        - slit: Input 'x' or 'y' to define the slit direction along `x` or `y`.
        - light: Input 'S', 'P', 'CL', 'CR'. `S` and `P` polarized light is concerned with slit direction. `CL` and `CR` light is defined by light propagation direction, and notice the propagation direction of light have a negative component in z-axis.
        - omega, theta, phi: Sample rotation angles in the rules of right hand rules with units of `degrees`.
        - light_roll, light_elevation, light_azimuth: Light direction angles with units of `degrees`.
        
        Returns
        -------
        - rotatedPolVec: The corresponding polarization vector after rotation.
        
        Examples
        --------
        >>> gen_PolVec('x', 'S', 0.0, 0.0, 0.0)
        array([0., 1., 0.])
        '''
        # (Ex, Ey) -- S|P: (1,0) or (0,1), CL: (1,-i), CR: (1,i) 
        artifacts = 10
        magicSwitch = 1 # slit == 'x' or 'xy'
        if self.slit == 'y':
            magicSwitch = -1

        SwitchSP = magicSwitch*np.array([-1, 0, 1])
        if self.light_polType == 'S':
            self.light_PolVec = np.where(SwitchSP<0, 0, SwitchSP)
            
        elif self.light_polType == 'P':
            self.light_PolVec = np.where(-SwitchSP<0, 0, -SwitchSP)

        elif self.light_polType == 'CL':
            self.Pol_Chi = 45.0
            self.Pol_delta = -90.0
            self.light_PolVec = np.array([-1j,0,1])/np.sqrt(2)
        
        elif self.light_polType == 'CR':
            self.Pol_Chi = 45.0
            self.Pol_delta = 90.0
            self.light_PolVec = np.array([1j,0,1])/np.sqrt(2)

        elif self.light_polType == 'EP': # Elliptically polarized light
            Chi = np.radians(self.Pol_Chi)
            delta = np.radians(self.Pol_delta)
            self.light_PolVec = np.array([np.sin(Chi)*np.exp(1j*delta), 0, np.cos(Chi)])

        elif self.light_polType == 'UP': # Unpolarized light
            u = np.linspace(0, 2*np.pi, artifacts)
            pol = np.zeros((3, artifacts))
            pol[0] = np.cos(u)
            pol[2] = np.sin(u)
            self.light_PolVec = pol
        
        elif self.light_polType == 'Iso': # Isotropic light
            uu = np.linspace(0, 2*np.pi, artifacts)
            vv = np.linspace(0, np.pi, artifacts)
            u, v = np.meshgrid(uu, vv, indexing='ij')
            u = u.flatten()
            v = v.flatten()
            pol = np.zeros((3, artifacts**2))
            pol[0] = np.sin(v)*np.cos(u)
            pol[1] = np.cos(v)
            pol[2] = np.sin(v)*np.sin(u)
            self.light_PolVec = pol
        else:
            raise ValueError("light_polType must be 'S', 'P', 'CL', 'CR', 'EP', 'UP', or 'Iso'.")
        if self.polarRotateLight:
            rotateLight = self.realRotation3D_matrix('omega',self.light_roll) @ self.realRotation3D_matrix('phi',self.light_azimuth)
        else:
            rotateLight = self.realRotation3D_matrix('phi',self.light_azimuth) @ self.realRotation3D_matrix('theta',self.light_elevation) @ self.realRotation3D_matrix('omega',self.light_roll)
        
        self.light_PolVec = rotateLight @ self.light_PolVec
        self.light_PropDir = rotateLight @ np.array([0.0,-1.0,0.0])


        

    def JonesNotation(self):
        '''
        Jones Notation for light polarization.

        Returns
        -------
        - jonesDict: A dictionary for Jones Notation.

        Examples
        --------
        >>> JonesNotation()
        {'H': array([1., 0.]), 'V': array([0., 1.]), 'D': array([0.70710678+0.j, 0.70710678+0.j]), 'A': array([ 0.70710678+0.j, -0.70710678+0.j]), 'R': array([0.70710678+0.j, 0.-0.70710678j]), 'L': array([0.70710678+0.j, 0.+0.70710678j])}
        '''
        jonesDict = {}
        jonesDict['H'] = np.array([1,0]) # Horizontal polarization
        jonesDict['V'] = np.array([0,1]) # Vertical polarization
        jonesDict['D'] = np.array([1,1])/np.sqrt(2) # +45 degree linear polarization
        jonesDict['A'] = np.array([1,-1])/np.sqrt(2) # -45 degree linear polarization
        jonesDict['R'] = np.array([1,-1j])/np.sqrt(2) # Right hand circular polarization
        jonesDict['L'] = np.array([1,1j])/np.sqrt(2) # Left hand circular polarization
        return jonesDict

# ============================================================================
# 02/32  orbital.py
# ============================================================================

# Created on Sat Feb 22 12:28:01 2025

# Author: Hongze Gu
# Discription: 


# The MIT License (MIT)

# Copyright © 2025 Hongze Gu, email guhongze@163.com 

# Permission is hereby granted, free of charge, to any person obtaining a copy of this software 
# and associated documentation files (the “Software”), to deal in the Software without 
# restriction, including without limitation the rights to use, copy, modify, merge, publish, 
# distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the 
# Software is furnished to do so, subject to the following conditions:

# The above copyright notice and this permission notice shall be included in all copies or 
# substantial portions of the Software.

# THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING 
# BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND 
# NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, 
# DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING 
# FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.


import numpy as np
import matplotlib.pyplot as plt
import linecache
import os
from math import factorial
import scipy.special as sc

ao = 5.29177*10**-1 #in units of angstroms
me = 9.11*10**-31
hb = 6.626e-34/2/np.pi
q = 1.602e-19
Eo = 8.85e-12
mp = 1.67*10**-27
A = 10**-10


def Y_real(l,m,theta,phi):
    '''
    A real basis of spherical harmonics Ylm.
    see https://en.wikipedia.org/wiki/Spherical_harmonics#Visualization_of_the_spherical_harmonics
    
    Y_l,m
    = i/sqrt(2) (Y^-|m|_l - (-1)^m Y^|m|_l), if m < 0
      Y^0_l, if m = 0
      1/sqrt(2) (Y^-|m|_l + (-1)^m Y^|m|_l), if m > 0
    
    = sqrt(2) (-1)^m Im[ Y^|m|_l ], if m < 0
      Y^0_l, if m = 0
      sqrt(2) (-1)^m Re[ Y^|m|_l ], if m > 0
    
    Instead of the complex orbitals described above, 
    it is common, especially in the chemistry literature, 
    to use real atomic orbitals. see https://en.wikipedia.org/wiki/Atomic_orbital

    l=0, m = 0 --> s
    
    l=1, m =-1 --> p_y
         m = 0 --> p_z
         m = 1 --> p_x

    l=2, m =-2 --> d_xy
         m =-1 --> d_yz
         m = 0 --> d_z2
         m = 1 --> d_xz
         m = 2 --> d_x2-y2
    
    l=3, m =-3 --> f_y(3x2-y2)
         m =-2 --> f_xyz
         m =-1 --> f_yz2
         m = 0 --> f_z3
         m = 1 --> f_xz2
         m = 2 --> f_z(x2-y2)
         m = 3 --> f_x(x2-3y2)


    Args:

        l: int orbital angular momentum, up to l=7 supported
        
        m: int, azimuthal angular momentum |m|<=l
        
        theta: float, angle in spherical coordinates, radian measured from the z-axis [0,pi]
        
        phi: float, angle in spherical coordinates, radian measured from the x-axis [0,2pi]

    Returns:

        Real float, value of spherical harmonic evaluated at theta,phi
    '''
    if m < 0:
        return np.sqrt(2)*(-1)**m*np.imag(Y(l,m,theta,phi))
    elif m == 0:
        return Y(l,m,theta,phi)
    elif m > 0:
        return np.sqrt(2)*(-1)**m*np.real(Y(l,m,theta,phi))


def visualize_Y_real_3D(l, m):
    """
    可视化球谐函数Y(l, m)的实部的3D曲面图。
    
    *参数*:
        - l: 角量数，定义了球谐函数的阶数。
        - m: 磁量数，定义了球谐函数的对称性。
    *输出*:
        - 生成一个3D曲面图，展示Y(l, m)的实部的分布。
    """
    # 生成θ和φ的网格数据
    theta = np.linspace(0, np.pi, 100)
    phi = np.linspace(0, 2 * np.pi, 100)
    theta_grid, phi_grid = np.meshgrid(theta, phi)
    
    # 计算Y(l, m, theta, phi)的实部
    Y_real_grid = Y_real(l, m, theta_grid, phi_grid)
    
    # 将球坐标系转换为直角坐标系
    # 假设r=1（单位球面）
    r = Y_real_grid
    x = r * np.sin(theta_grid) * np.cos(phi_grid)
    y = r * np.sin(theta_grid) * np.sin(phi_grid)
    z = r * np.cos(theta_grid)
    
    # 创建3D图形
    fig = plt.figure(figsize=(10, 8))
    ax = fig.add_subplot(111, projection='3d')
    
    # 绘制3D曲面
    surf = ax.plot_surface(x, y, z, cmap=plt.cm.coolwarm, #facecolors=plt.cm.coolwarm(Y_real_grid), 
                           linewidth=0, antialiased=False, alpha=0.8)
    
    # 设置颜色条
    fig.colorbar(surf, ax=ax, shrink=0.5, aspect=5)
    
    # 设置坐标轴标签
    ax.set_xlabel('X')
    ax.set_ylabel('Y')
    ax.set_zlabel('Z')
    
    # 设置图形标题
    ax.set_title(f'Real Spherical Harmonics Y(l={l},m={m})')
    
    # 自定义视角
    ax.view_init(elev=30, azim=45)
    
    plt.show()




def value_one(theta,phi):
    '''
    Flexible generation of the number 1.0, in either float or array format

    *args*:

        - **theta**: float or numpy array of float

        - **phi**: float or numpy array of float

    *return*:

        **out**: float or numpy array of float, evaluated to 1.0, of same shape and type
        as **theta**, **phi**

    ***
    '''
    if type(theta)==np.ndarray:
        out =np.ones(np.shape(theta))
    if type(phi)==np.ndarray:
        out = np.ones(np.shape(phi))
    elif type(theta)!=np.ndarray and type(phi)!=np.ndarray:
        out = 1.0
    return out



def Y(l,m,theta,phi):
    '''
    Check this on https://en.wikipedia.org/wiki/Table_of_spherical_harmonics
    Spherical harmonics, defined here up to l = 7 for future discovery of giant artificial atoms. Actually l = 4 is enough. 
    This allows for photoemission from initial states up to and including f-electrons (final states can be d- or g- like).
    Can be vectorized with numpy.vectorize() to allow array-like input
    
    *args*:

        - **l**: int orbital angular momentum, up to l=7 supported
        
        - **m**: int, azimuthal angular momentum |m|<=l
        
        - **theta**: float, angle in spherical coordinates, radian measured from the z-axis [0,pi]
        
        - **phi**: float, angle in spherical coordinates, radian measured from the x-axis [0,2pi]

    *return*:

        - complex float, value of spherical harmonic evaluated at theta,phi
    
    '''
    
    
    if l == 0:
        if m==0:
            return 0.5*np.sqrt(1.0/np.pi)*value_one(theta,phi)
        else:
            return 0.0 
               
    elif l == 1:
        if abs(m) == 1:
            return -np.sign(m)*0.5*np.sqrt(3.0/(2*np.pi))*np.exp(m*1.0j*phi)*np.sin(theta)
        elif m == 0:
            return 0.5*np.sqrt(3.0/np.pi)*np.cos(theta) 
        else:
            return 0.0

    elif l == 2:
        if abs(m) == 2:
            return 0.25*np.sqrt(15.0/(2*np.pi))*np.exp(m*1.0j*phi)*np.sin(theta)**2
        elif abs(m) == 1:
            return -np.sign(m)*0.5*np.sqrt(15.0/(2*np.pi))*np.exp(m*1.0j*phi)*np.sin(theta)*np.cos(theta)
        elif m==0:
            return 0.25*np.sqrt(5/np.pi)*(3*np.cos(theta)**2-1)
        else:
            return 0.0

    elif l == 3:
        if abs(m) == 3:
            return -np.sign(m)*1.0/8*np.sqrt(35/np.pi)*np.exp(m*1.0j*phi)*np.sin(theta)**3
        elif abs(m) == 2:
            return 1.0/4*np.sqrt(105/(2*np.pi))*np.exp(m*1.0j*phi)*np.sin(theta)**2*np.cos(theta)
        elif abs(m) == 1:
            return -np.sign(m)*1.0/8*np.sqrt(21/np.pi)*np.exp(m*1.0j*phi)*np.sin(theta)*(5*np.cos(theta)**2-1)
        elif m == 0:
            return 1.0/4*np.sqrt(7/np.pi)*(5*np.cos(theta)**3-3*np.cos(theta))
        else:
            return 0.0

    elif l == 4:
        if abs(m) == 4:
            return 3/16.*np.sqrt(35./2/np.pi)*np.sin(theta)**4*np.exp(m*1.0j*phi)
        elif abs(m) == 3:
            return -np.sign(m)*3/8.*np.sqrt(35/np.pi)*np.sin(theta)**3*np.cos(theta)*np.exp(m*1.0j*phi)
        elif abs(m) == 2:
            return 3./8.*np.sqrt(5/2/np.pi)*np.sin(theta)**2*(7*np.cos(theta)**2-1.0)*np.exp(m*1.0j*phi) 
        elif abs(m) == 1:
            return -np.sign(m)*3./8*np.sqrt(5/np.pi)*np.sin(theta)*(7*np.cos(theta)**3-3*np.cos(theta))*np.exp(m*1.0j*phi)
        elif m == 0:
            return 3./16.*np.sqrt(1./np.pi)*(35.*np.cos(theta)**4 - 30.*np.cos(theta)**2 + 3.0)
        else:
            return 0.0
  
    elif l == 5:
        if abs(m) == 5:
            return -np.sign(m)*3/32.*np.sqrt(77/np.pi)*np.sin(theta)**5*np.exp(m*1.0j*phi)
        elif abs(m) == 4:
            return 3/16.*np.sqrt(385/(2*np.pi))*np.sin(theta)**4*np.cos(theta)*np.exp(m*1.0j*phi)
        elif abs(m) == 3:
            return -np.sign(m)*1/32.*np.sqrt(385/np.pi)*np.sin(theta)**3*(9*np.cos(theta)**2-1.0)*np.exp(m*1.0j*phi)
        elif abs(m) == 2:
            return 1./8.*np.sqrt(1155/(2*np.pi))*np.sin(theta)**2*(3*np.cos(theta)**3-np.cos(theta))*np.exp(m*1.0j*phi) 
        elif abs(m) == 1:
            return -np.sign(m)*1./16*np.sqrt(165/(2*np.pi))*np.sin(theta)*(21*np.cos(theta)**4-14*np.cos(theta)**4+1.0)*np.exp(m*1.0j*phi)
        elif m == 0:
            return 1./16.*np.sqrt(11./np.pi)*(63*np.cos(theta)**5 - 70*np.cos(theta)**3 + 15*np.cos(theta))
        else:
            return 0.0
        
    elif l == 6:
        if abs(m) == 6:
            return 1/64 * np.sqrt(3003/np.pi) * np.sin(theta)**6 * np.exp(m*1.0j*phi)
        elif abs(m) == 5:
            return -np.sign(m) * 3/32 * np.sqrt(1001/np.pi) * np.sin(theta)**5 * np.cos(theta) * np.exp(m*1.0j*phi)
        elif abs(m) == 4:
            return 3/32 * np.sqrt(91/(2*np.pi)) * np.sin(theta)**4 * (11*np.cos(theta)**2 - 1) * np.exp(m*1.0j*phi)
        elif abs(m) == 3:
            return -np.sign(m) * 1/32 * np.sqrt(1365/np.pi) * np.sin(theta)**3 * (11*np.cos(theta)**3 - 3*np.cos(theta)) * np.exp(m*1.0j*phi)
        elif abs(m) == 2:
            return 1/64 * np.sqrt(1365/np.pi) * np.sin(theta)**2 * (33*np.cos(theta)**4 - 18*np.cos(theta)**2 + 1) * np.exp(m*1.0j*phi)
        elif abs(m) == 1:
            return -np.sign(m) * 1/16 * np.sqrt(273/(2*np.pi)) * np.sin(theta) * (33*np.cos(theta)**5 - 30*np.cos(theta)**3 + 5*np.cos(theta)) * np.exp(m*1.0j*phi)
        elif m == 0:
            return 1/32 * np.sqrt(13/np.pi) * (231*np.cos(theta)**6 - 315*np.cos(theta)**4 + 105*np.cos(theta)**2 - 5)
        else:
            return 0.0
    
    elif l == 7:
        if abs(m) == 7:
            return -np.sign(m) * 3/64 * np.sqrt(715/(2*np.pi)) * np.sin(theta)**7 * np.exp(m*1.0j*phi)
        elif abs(m) == 6:
            return 3/64 * np.sqrt(5005/np.pi) * np.sin(theta)**6 * np.cos(theta) * np.exp(m*1.0j*phi)
        elif abs(m) == 5:
            return -np.sign(m) * 3/64 * np.sqrt(385/(2*np.pi)) * np.sin(theta)**5 * (13*np.cos(theta)**2 - 1) * np.exp(m*1.0j*phi)
        elif abs(m) == 4:
            return 3/32 * np.sqrt(385/(2*np.pi)) * np.sin(theta)**4 * (13*np.cos(theta)**3 - 3*np.cos(theta)) * np.exp(m*1.0j*phi)
        elif abs(m) == 3:
            return -np.sign(m) * 3/64 * np.sqrt(35/(2*np.pi)) * np.sin(theta)**3 * (143*np.cos(theta)**4 - 66*np.cos(theta)**2 + 3) * np.exp(m*1.0j*phi)
        elif abs(m) == 2:
            return 3/64 * np.sqrt(35/np.pi) * np.sin(theta)**2 * (143*np.cos(theta)**5 - 110*np.cos(theta)**3 + 15*np.cos(theta)) * np.exp(m*1.0j*phi)
        elif abs(m) == 1:
            return -np.sign(m) * 1/64 * np.sqrt(105/(2*np.pi)) * np.sin(theta) * (429*np.cos(theta)**6 - 495*np.cos(theta)**4 + 135*np.cos(theta)**2 - 5) * np.exp(m*1.0j*phi)
        elif m == 0:
            return 1/32 * np.sqrt(15/np.pi) * (429*np.cos(theta)**7 - 693*np.cos(theta)**5 + 315*np.cos(theta)**3 - 35*np.cos(theta))
        else:
            return 0.0

    else:
        return 0.0
    

# 可视化工具
def visualize_Y(l, m):
    """
    *功能*: 可视化球谐函数Y(l, m)的实部和虚部。根据给定的角量数l和磁量数m,生成球谐函数Y(l, m)的实部和虚部的二维颜色图。

    *参数*:

        - l: 角量数，定义了球谐函数的阶数。
        
        - m:磁量数，定义了球谐函数的对称性。
        

    *输出*:

        - 显示两个二维颜色图，分别表示Y(l, m)的实部和虚部随θ和φ的变化情况。
    """
    # 生成θ和φ的网格数据
    theta = np.linspace(0, np.pi, 100)
    phi = np.linspace(0, 2 * np.pi, 100)
    # phi = np.linspace(-1 * np.pi, 1 * np.pi, 100)
    theta_grid, phi_grid = np.meshgrid(theta, phi)

    # 计算Y(l, m, theta, phi)
    Y_grid = Y(l, m, theta_grid, phi_grid)

    # 分离实部和虚部
    real_part = np.real(Y_grid)
    imag_part = np.imag(Y_grid)

    # 创建一个图形，包含两个子图
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 6))

    # 绘制实部的颜色图
    im1 = ax1.pcolormesh(phi_grid, theta_grid, real_part, cmap='coolwarm')
    ax1.set_title(f'Y(l={l},m={m}) Real')
    ax1.set_xlabel(r'$\rm{\phi}$ (rad)')
    ax1.set_ylabel(r'$\rm{\theta}$ (rad)')
    plt.colorbar(im1, ax=ax1)

    # 绘制虚部的颜色图
    im2 = ax2.pcolormesh(phi_grid, theta_grid, imag_part, cmap='coolwarm')
    ax2.set_title(f'Y(l={l},m={m}) Imaginary')
    ax2.set_xlabel(r'$\rm{\phi}$ (rad)')
    ax2.set_ylabel(r'$\rm{\theta}$ (rad)')
    plt.colorbar(im2, ax=ax2)

    plt.tight_layout()
    plt.show()



filename = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'atomic_mass.txt')
def get_mass_from_number(N_at):
    '''

    Pull atomic mass for the indicated atomic number
    
    *args*:

        - **N_at**: int, atomic number
        
    *return*:

        - float, atomic mass, in atomic mass units
    
    ***
    '''
    try:
        return float(linecache.getline(filename,int(N_at)).split('\t')[2][:-1])
    except IndexError:
        print('ERROR: Invalid atomic number, returning mass = 0.')
        return 0.0



def R(Z_ind, n, l, r):
    
    '''
    
    Define the radial part for the hydrogenic orbital
    related to the orbital defined with atomic number.
    
    
    *args*:

        - **Z_ind**: int, atomic number
        
        - **n**: int, main quantum number

        - **l**: int, orbital angular momentum

        - **r**: float, distance in the unit angstrom
        
    *return*:
    
        - Float of radial function value
        
    ***
    '''
    
    mn = get_mass_from_number(Z_ind)
    au = (4*np.pi*Eo*hb**2*(mn*mp+me))/(q**2*mn*mp*me)
    
    return (np.sqrt((2*Z_ind*A/(n*au))**3*factorial(n-l-1)/(2*n*factorial(n+l)))*np.exp(-Z_ind*r*A/(n*au))*(2*Z_ind*r*A/(n*au))**l*sc.genlaguerre(n-l-1,l*2+1)(2*Z_ind*r*A/(n*au)))


def Psi_nlm_real(Z_ind, n, l, m, r, theta, phi):
    return Y_real(l, m, theta, phi)*R(Z_ind, n, l, r)


def cartesian_to_spherical(x, y, z):
    """
    将三维直角坐标系坐标(x, y, z)转换为球坐标系坐标(r, theta, phi)。
    
    *参数*:
        - x: x坐标
        - y: y坐标
        - z: z坐标
        
    *返回*:
        - r: 半径
        - theta: 极角（0 ≤ theta ≤ π）
        - phi: 方位角（0 ≤ phi < 2π）
    """
    r = np.sqrt(x**2 + y**2 + z**2)
    theta = np.arccos(z / r) # if r != 0 else 0.0
    phi = np.arctan2(y, x)
    # 确保phi在[0, 2π)范围内
    phi = np.where(phi < 0, phi + 2 * np.pi, phi)
    return r, theta, phi


def visualize_Psi_nlm_real_3D(Z_ind, n, l, m):
    """
    可视化原子波函数Psi_nlm_real的3D等势面图。
    
    *参数*:
        - Z_ind: 原子序数
        - n: 主量子数
        - l: 角量数
        - m: 磁量数
    *输出*:
        - 生成一个3D等势面图，展示Psi_nlm_real的分布。
    """
    
    
    # 生成3维网格数据
    L = 20
    x = np.linspace(-L, L, 100)
    y = np.linspace(-L, L, 100)
    z = np.linspace(-L, L, 100)
    
    x_grid, y_grid, z_grid = np.meshgrid(x, y, z, indexing='ij')
    
    # 将直角坐标系转换为球坐标系
    r, theta, phi = cartesian_to_spherical(x_grid, y_grid, z_grid)

    Psi_grid = Psi_nlm_real(Z_ind, n, l, m, r, theta, phi)
    Psi_abs = np.abs(Psi_grid)
    
    # 创建一个图形，包含三个子图
    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(18, 5))
    
    # 在xy平面上切割（z=0）
    z_index = 50  # 固定z轴的中间位置
    xy_data = Psi_abs[:, :, z_index]
    
    # 在xz平面上切割（y=0）
    y_index = 50  # 固定y轴的中间位置
    xz_data = Psi_abs[:, y_index, :]
    
    # 在yz平面上切割（x=0）
    x_index = 50  # 固定x轴的中间位置
    yz_data = Psi_abs[x_index, :, :]
    
    # 绘制xy平面
    im1 = ax1.pcolormesh(x_grid[:, :, z_index], y_grid[:, :, z_index], xy_data, 
                          cmap='magma', shading='auto')
    ax1.set_title(f'Ψ({n}'+('s', 'p', 'd', 'f', 'g', 'h', 'i', 'j')[l]+f'{m})'+f' XY Plane (z={z_grid[0,0,z_index]:.2f} Å)')
    ax1.set_xlabel('X (Å)')
    ax1.set_ylabel('Y (Å)')
    plt.colorbar(im1, ax=ax1)
    
    # 绘制xz平面
    im2 = ax2.pcolormesh(x_grid[:, y_index, :], z_grid[:, y_index, :], xz_data, 
                          cmap='magma', shading='auto')
    ax2.set_title(f'Ψ({n}'+('s', 'p', 'd', 'f', 'g', 'h', 'i', 'j')[l]+f'{m})'+f' XZ Plane (y={y_grid[0,y_index,0]:.2f} Å)')
    ax2.set_xlabel('X (Å)')
    ax2.set_ylabel('Z (Å)')
    plt.colorbar(im2, ax=ax2)
    
    # 绘制yz平面
    im3 = ax3.pcolormesh(y_grid[x_index, :, :], z_grid[x_index, :, :], yz_data, 
                          cmap='magma', shading='auto')
    ax3.set_title(f'Ψ({n}'+('s', 'p', 'd', 'f', 'g', 'h', 'i', 'j')[l]+f'{m})'+f' YZ Plane (x={x_grid[x_index,0,0]:.2f} Å)')
    ax3.set_xlabel('Y (Å)')
    ax3.set_ylabel('Z (Å)')
    plt.colorbar(im3, ax=ax3)
    
    plt.tight_layout()
    
    # # 设置图形标题
    # plt.gcf().canvas.set_window_title(f'Atomic Orbital Ψ({n}'+('s', 'p', 'd', 'f', 'g', 'h', 'i', 'j')[l]+f'{m})')
    plt.show()
    #np.save(f'./H_atom_waveFunction/Ψ{n}'+('s', 'p', 'd', 'f', 'g', 'h', 'i', 'j')[l]+f'{m}.npy', Psi_abs)


# 示例使用

# ============================================================================
# 03/32  arpes.py
# ============================================================================

# Created on Tue Oct. 7 23:46:24 2025

# Author: Hongze Gu
# Discription: Simulate the light polarization, sample rotation and photoelectrons emission angel in ARPES experiments.


# The MIT License (MIT)

# Copyright © 2025 Hongze Gu, email guhongze@163.com 

# Permission is hereby granted, free of charge, to any person obtaining a copy of this software 
# and associated documentation files (the “Software”), to deal in the Software without 
# restriction, including without limitation the rights to use, copy, modify, merge, publish, 
# distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the 
# Software is furnished to do so, subject to the following conditions:

# The above copyright notice and this permission notice shall be included in all copies or 
# substantial portions of the Software.

# THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING 
# BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND 
# NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, 
# DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING 
# FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

import numpy as np
from module_guis.light import light
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
from matplotlib.animation import FuncAnimation
import matplotlib.ticker as mticker

class arpes(light):
    '''
    A class to simulate the light polarization, sample rotation and photoelectrons emission angel in ARPES experiments.
    
    Attributes
    -------
    - light_polar: Light polarization vector in the lab frame. Default is [1,0,0] (p-polarization).
    - sample_rot: Sample rotation matrix from the lab frame to the sample frame. Default is identity matrix (no rotation).
    - electron_emission: Photoelectron emission direction vector in the lab frame. Default is [0,0,1] (normal emission).
    
    Methods
    -------
    - set_light_polarization(polar_type): Set the light polarization vector based on the specified type ('p', 's', 'c+', 'c-').
    - set_sample_rotation(axis, angle): Set the sample rotation matrix based on the specified axis ('X', 'Y', 'Z') and angle in degrees.
    - set_electron_emission(theta, phi): Set the photoelectron emission direction vector based on the specified polar (theta) and azimuthal (phi) angles in degrees.
    
    Examples
    --------
    >>> arpes_sim = arpes()
    >>> arpes_sim.set_light_polarization('p')
    >>> arpes_sim.set_sample_rotation('Y', 30)
    >>> arpes_sim.set_electron_emission(45, 60)
    >>> print(arpes_sim.light_polar)
    [1. 0. 0.]
    >>> print(arpes_sim.sample_rot)
    [[ 0.8660254  0.         0.5      ]
     [ 0.         1.         0.       ]
     [-0.5        0.         0.8660254]]
    >>> print(arpes_sim.electron_emission)
    [0.35355339 0.61237244 0.70710678]
    '''
    def __init__(self, hv=6.994, light_azimuth=-45.0, light_elevation=0.0, light_roll=0.0, omega=0.0, theta=0.0, phi=0.0, light_polType='P', Pol_Chi=45.0, Pol_delta=90.0, 
                 slit='x', slitAcceptedAngle=30.0, mcpPixels={'angle':100, 'Ek':100}, work_func=4.3, V0=0, Eb=[4.3-6.994, 0], userDefined=False, Krange=[[-1.0, 1.0], [-1.0, 1.0]], Epoints=100, Kpoints=100):
        
        super().__init__(hv, light_azimuth, light_elevation, light_roll, slit, omega, theta, phi, light_polType, Pol_Chi, Pol_delta)
        self.constants = {
            'h': 4.1356676969e-15,  # eV·s
            'hbar': 6.5821195695e-16,  # eV·s
            'm_e': 9.10938356e-31,    # kg
            'e_charge': 1.602176634e-19,  # C
            'angstrom_to_meter': 1e-10,  # m
            'eV_to_Joule': 1.602176634e-19,  # J/eV
            'c': 299792458.0  # m/s
        }
        # self.angleMomentumFactor = np.sqrt(2 * self.constants['m_e'] * self.constants['eV_to_Joule']) / self.constants['hbar'] / self.constants['angstrom_to_meter']  # in Å^-1 (original buggy: hbar in eV·s, angstrom_to_meter in m)
        hbar_J = self.constants['hbar'] * self.constants['eV_to_Joule']  # Convert hbar from eV·s to J·s
        self.angleMomentumFactor = np.sqrt(2 * self.constants['m_e'] * self.constants['eV_to_Joule']) * self.constants['angstrom_to_meter'] / hbar_J  # in Å^-1 (fixed)

        self.work_func = work_func  # Default work function in eV
        self.Eb = Eb  # Default binding energy in eV
        self.useUserDefinedKrange = userDefined # Whether to use user-defined k-space range, if False, the k-space range will be determined by hv, work_func and slitAcceptedAngle
        self.Krange = Krange  # Default k-space range in Å^-1
        self.slitAcceptedAngle = slitAcceptedAngle/2  # Default slit accepted angle in degrees
        self.mcpPixels = mcpPixels  # Default MCP pixels along the slit (angle) direction and energy direction
        self.Epoints = Epoints
        self.Kpoints = Kpoints  # Default number of energy and momentum points
        self.V0 = V0  # Inner potential in eV, default is 0.0 eV
        self.E = None  # Kinetic energy grid in eV
        self.Kx = None  # Kx grid in Å^-1
        self.Ky = None  # Ky grid in Å^-1
        self.Kz = None  # Kz grid in Å^-1
        self.Kxyz = None# ( Kx.flatten(), Ky.flatten(), Kz.flatten() )
        self.update_EmissionKvectors()
       
        self.sampleSize = 0.2
        self.sampleThick = 0.05
        self.sample8points = self.makeSamplePointsFromSizeThick(self.sampleSize, self.sampleThick)
        self.sample8points_rot = None
        self.sample8points_rot_sample = None
        self.update_SampleRotationStatus()

        self.fig = None
        self.axLab = None
        self.axSample = None
        self.axKspace = None
        self.playGroundOpened = False
        self.makeAnimation = False
        self.firstTimeDraw_sFS = True


    def makeSamplePointsFromSizeThick(self, size, thick):
        points = np.array([
            [-size, -thick, -size],
            [ size, -thick, -size],
            [ size, -thick,  size],
            [-size, -thick,  size],
            [-size,  0,     -size],
            [ size,  0,     -size],
            [ size,  0,      size],
            [-size,  0,      size]
        ])
        return points

    def getFacesIndexOfPoints(self):
        return [
            [0, 1, 5, 4],  # Bottom face
            [3, 2, 6, 7],  # Top face
            [0, 3, 7, 4],  # Back face
            [1, 2, 6, 5],  # Front face
            [0, 1, 2, 3],  # Left face
            [4, 5, 6, 7]   # Right face
        ]
    
    def getEdgesIndexOfPoints(self):
        return [
            (0, 1), (1, 2), (2, 3), (3, 0),  # Bottom face edges
            (4, 5), (5, 6), (6, 7), (7, 4),  # Top face edges
            (0, 4), (1, 5), (2, 6), (3, 7)   # Side edges
        ]
    

    def update_sample8points6faces(self, sampleSize=None, sampleThick=None):
        if sampleSize != None:
            self.sampleSize = sampleSize
        if sampleThick != None:
            self.sampleThick = sampleThick
        if (sampleSize != None) or (sampleThick != None):
            self.sample8points = self.makeSamplePointsFromSizeThick(self.sampleSize, self.sampleThick)
            self.update_SampleRotationStatus()

    def update_SampleRotationStatus(self):
        self.sample8points_rot = (self.Rsample @ self.sample8points.T).T
        self.sample8points_rot_sample = (self.T @ self.sample8points_rot.T).T

    

    def create_Playground(self, makeAnimation=False):
        '''
        Create a 3D playground to visualize the lab frame and sample frame, including light propagation, polarization, sample orientation, and electron emission.

        Returns
        -------
        fig : matplotlib.figure.Figure
            The created 3D figure.
        ax : matplotlib.axes._subplots.Axes3DSubplot
            The 3D axes of the figure.

        Examples
        --------
        >>> arpes_sim = arpes()
        >>> fig, ax = arpes_sim.create_Playground()
        >>> plt.show()
        '''
        self.makeAnimation = makeAnimation
        if not makeAnimation:
            plt.ioff()
        fig = plt.figure(figsize=(18, 6))
        ax1 = fig.add_subplot(131, projection='3d')
        ax2 = fig.add_subplot(132, projection='3d')
        ax3 = fig.add_subplot(133, projection='3d')

        self.axLab = ax1
        self.axSample = ax2
        self.axKspace = ax3
        self.fig = fig

        self.playGroundOpened = True
        self.firstTimeDraw_sFS =True

        return fig, ax1, ax2, ax3

    def Freeze_Playground(self, makeAnimation=False):
        self.makeAnimation = makeAnimation
        if not makeAnimation:
            plt.ioff()
        plt.show()
        self.playGroundOpened = False


    def setup_Playground(self):
        if not self.playGroundOpened:
            raise RuntimeError("Playground not opened. Please call create_Playground() first.")
        ax1 = self.axLab
        ax2 = self.axSample
        ax3 = self.axKspace

        # Set limits and labels
        ax1.set_xlim([-0.3, 1])
        ax1.set_ylim([-0.3, 1])
        ax1.set_zlim([-0.3, 1])
        ax1.set_xlabel('X')
        ax1.set_ylabel('Y')
        ax1.set_zlabel('Z')

        ax2.set_xlim([-0.3, 1])
        ax2.set_ylim([-0.3, 1])
        ax2.set_zlim([-0.3, 1])
        ax2.set_xlabel("X'")
        ax2.set_ylabel("Y'")
        ax2.set_zlabel("Z'")

        shrinkFactor = 1
        klimits = shrinkFactor * self.angleMomentumFactor * np.sqrt(self.hv - self.work_func + self.V0)  # in Å^-1
        ax3.set_xlim([-klimits, klimits])
        ax3.set_ylim([-klimits, klimits])
        ax3.set_zlim([-klimits, klimits])
        ax3.set_xlabel('Kx (Å$^{-1}$)')
        ax3.set_ylabel('Ky (Å$^{-1}$)')
        ax3.set_zlabel('Kz (Å$^{-1}$)')
        

        # Plot coordinate axes
        origins = np.zeros((3, 3))
        basis_vectors = np.eye(3)

        ax1.quiver(*list(origins), *list(basis_vectors), color='k', length=1.0, normalize=True, label='Lab Frame')
        ax1.legend()

        ax2.quiver(*list(origins), *list(basis_vectors), color='r', length=1.0, normalize=True, label='Sample Frame')
        ax2.legend()

        ax1.text(1.05, 0, 0, 'X', color='k')
        ax1.text(0, 1.05, 0, 'Y', color='k')
        ax1.text(0, 0, 1.05, 'Z', color='k')
        ax2.text(1.05, 0, 0, "X'", color='r')
        ax2.text(0, 1.05, 0, "Y'", color='r')
        ax2.text(0, 0, 1.05, "Z'", color='r')

        ax1.set_title('Lab Frame')
        ax1.set_box_aspect((1,1,1))  # 设置纵横比为1:1:1
        ax2.set_title('Sample Frame')
        ax2.set_box_aspect((1,1,1))  # 设置纵横比为1:1:1
        ax3.set_title('K-space')
        ax3.set_box_aspect((1,1,1))  # 设置纵横比为1:1:1

    
    def draw_Sample(self, whichFrame='Lab', drawSampleFrame=True, drawAxis=True, sampleColor='m', alphaValue=0.5, pause=False, pauseTime=0.1):
        if not self.playGroundOpened:
            raise RuntimeError("Playground not opened. Please call create_Playground() first.")
        
        if whichFrame == 'Lab':
            ax = self.axLab
            points = self.sample8points_rot
            if drawAxis:
                basis_vectors = self.R @ np.eye(3) # vertical vector of sample axes in lab frame 
            axisColor = 'r'
            axisPrime = "'"  
        elif whichFrame == 'Sample':
            ax = self.axSample
            points = self.sample8points_rot_sample
            if drawAxis:
                basis_vectors = (self.T @ np.eye(3)) # vertical vector of lab axes in sample frame 
            axisColor = 'k'
            axisPrime = ""  
        else:
            raise ValueError("whichFrame must be 'Lab' or 'Sample'")

        # Draw sample edges
        if drawSampleFrame:
            edges = self.getEdgesIndexOfPoints()
            for start, end in edges:
                ax.plot(*zip(points[start], points[end]), color=sampleColor, alpha=alphaValue)
        
        if drawAxis:
            origins = np.zeros((3, 3))
            ax.quiver(*list(origins), *list(basis_vectors), color=axisColor, length=self.sampleSize*1.2, alpha=alphaValue)
            ax.text(*(basis_vectors[:,0]*self.sampleSize*1.3), "X"+axisPrime, color=axisColor)
            ax.text(*(basis_vectors[:,1]*self.sampleSize*1.3), "Y"+axisPrime, color=axisColor)
            if whichFrame == 'Sample':
                ax.text(*(basis_vectors[:,1]*self.sampleSize*5), 'Electrons', color='k')
            ax.text(*(basis_vectors[:,2]*self.sampleSize*1.3), "Z"+axisPrime, color=axisColor)
        if pause:
            plt.pause(pauseTime)

    
    def draw_Light(self, whichFrame='Sample'):
        if not self.playGroundOpened:
            raise RuntimeError("Playground not opened. Please call create_Playground() first.")
        
        if whichFrame == 'Lab':
            ax = self.axLab
            PropDir = self.light_PropDir
            PolVec = self.light_PolVec
            
        elif whichFrame == 'Sample':
            ax = self.axSample
            PropDir = self.light_PropDir_sample
            PolVec = self.light_PolVec_sample
             
        else:
            raise ValueError("whichFrame must be 'Lab' or 'Sample'")
        
        # Draw light propagation direction
        ax.quiver(*list(-PropDir), *list(PropDir), color='purple', length=0.9, normalize=True, label='Light Propagation')
        waveLength_visual = self.wavelength * 2e-4

        for r in np.linspace(0, waveLength_visual, 18):
            k = 2 * np.pi / waveLength_visual   # Wave vector
            spacePhase = k * r
            Pr = np.real(np.exp(1j * spacePhase) * PolVec)  # Polarization vector at position r along propagation direction
            if self.light_polType in ["UP", "Iso"]:
                Pr_norm = 1
            else:
                Pr_norm = np.linalg.norm(Pr)
            ax.quiver(*list((r-1) * PropDir), *list(Pr), color='orange', length=waveLength_visual*Pr_norm, normalize=True, alpha=0.6)
        
        ax.text(*list(-PropDir*1.1), f'{self.light_polType} Light\nhv = {self.hv}eV', color='purple')


    def draw_ElectronEmission(self, whichFrame='Sample', kVector=None):
        if not self.playGroundOpened:
            raise RuntimeError("Playground not opened. Please call create_Playground() first.")
        
        if whichFrame == 'Lab':
            ax = self.axLab

        elif whichFrame == 'Sample':
            ax = self.axSample
            kVector = (self.T @ kVector)
        else:
            raise ValueError("whichFrame must be 'Lab' or 'Sample'")
        
        maxKvec = self.angleMomentumFactor * np.sqrt(self.hv - self.work_func)  # in Å^-1
        
        # Draw electron emission direction
        ax.quiver(*list(np.zeros(3)), *list(kVector), color='green', length=np.linalg.norm(kVector) / maxKvec, normalize=True, label='Electron Emission')
        ax.text(*list(kVector*1.05), 'Electron Emission', color='green')


    def draw_AnalyserSlit(self):
        ax = self.axLab
        u = np.linspace(0, np.pi, 100) # azimuthal angle
        v = np.linspace(0, np.pi, 100) # polar angle
        u, v = np.meshgrid(u, v)

        x = 0.5 * np.sin(v) * np.cos(u)
        y = 0.5 * np.sin(v) * np.sin(u) + 1
        z = 0.5 * np.cos(v) + 0.25

        ax.plot_surface(x, y, z, color='cyan', alpha=0.3)
        ax.plot([0, 0], [1, 1.5], [0.25, 0.25], color='blue', linestyle='--')
        ax.text(0, 1.55, 0.25, 'Analyser', color='blue')
        if self.slit == 'x':
            ax.plot([-0.2, 0.2], [1, 1], [0, 0], color='k', linestyle='-', linewidth=7)
            ax.text(0, 1, 0.1, 'Slit', color='k')
        elif self.slit == 'y':
            ax.plot([0, 0], [1, 1], [-0.2, 0.2], color='k', linestyle='-', linewidth=7)
            ax.text(0.1, 1, 0, 'Slit', color='k')   
        elif self.slit == 'xy':
            r = np.linspace(0, 0.2, 100)
            t = np.linspace(0, 2*np.pi, 100)
            r, t = np.meshgrid(r, t)

            x = r*np.cos(t)
            y = np.ones_like(r)
            z =r*np.sin(t)
            ax.plot_surface(x, y, z, color='k')
        

    def makeRotationAnimation(self, FrameBetween2State=36, pauseTime=0.1, rotateRoute=[[0,0,0],[0,45,0],[90,45,0],[90,45,90],[0,0,0]], sampleColor='m'):
        if not self.playGroundOpened:
            raise RuntimeError("Playground not opened. Please call create_Playground() first.")
        
        omegaPath = np.array([])
        thetaPath = np.array([])
        phiPath = np.array([])
        for i, route in enumerate(rotateRoute[:-1]):
            omegaPath = np.concatenate((omegaPath, np.linspace(route[0], rotateRoute[i+1][0], FrameBetween2State, endpoint=True)))
            thetaPath = np.concatenate((thetaPath, np.linspace(route[1], rotateRoute[i+1][1], FrameBetween2State, endpoint=True)))
            phiPath = np.concatenate((phiPath, np.linspace(route[2], rotateRoute[i+1][2], FrameBetween2State, endpoint=True)))
        totalFrames = len(omegaPath)
        
        def update(frame):
            self.modify_sampleRotation(omegaPath[frame], thetaPath[frame], phiPath[frame])
            self.update_SampleRotationStatus()
            self.update_EmissionKvectors()

            self.axLab.clear()
            self.axSample.clear()

            self.setup_Playground()
            self.draw_Sample('Lab', sampleColor=sampleColor, alphaValue=0.8, pause=False)
            self.draw_Sample('Sample', sampleColor=sampleColor, alphaValue=0.8, pause=False)
            self.draw_Light('Lab')
            self.draw_Light('Sample')
            self.draw_AnalyserSlit()
            self.draw_EmissionKvectors(pencentage=0.01)
            self.draw_FermiSurface('magma', frame/totalFrames)
        
        
        ani = FuncAnimation(self.fig, update, frames=totalFrames, interval=pauseTime*1000)
        # ani.save('arpes_rotation_animation.gif', writer='pillow', fps=10)
        return ani
        # for frame in range(totalFrames):
        #     update(frame)
        #     plt.pause(pauseTime)
        

    def kvector2ThetakPhik(self):
        '''
        Convert a k-vector in Å^-1 to polar (theta_k) and azimuthal (phi_k) angles in degrees.

        Parameters
        ----------
        kvector : array-like
            A 3-element array representing the k-vector in Å^-1.

        Returns
        -------
        k_magnitude: np.array
            Magnitude of k
        theta_k : float
            Polar angle
        phi_k : float
            Azimuthal angle

        Examples
        --------
        >>> arpes_sim = arpes()
        >>> kvec = np.array([0.5, 0.5, 0.707])
        >>> theta_k, phi_k = arpes_sim.kvector2ThetakPhik(kvec)
        >>> print(f"Theta_k: {theta_k}, Phi_k: {phi_k}")
        Theta_k: 45.0, Phi_k: 45.0
        '''
        kx, ky, kz = self.Kxyz
        k_magnitude = np.sqrt(kx**2 + ky**2 + kz**2)

        # Avoid division by zero and invalid values
        safe_k_mag = np.where(k_magnitude > 0, k_magnitude, 1)
        theta_k = np.arccos(np.clip(kz / safe_k_mag, -1, 1))
        theta_k = np.where(k_magnitude > 0, theta_k, 0)
        phi_k = np.arctan2(ky, kx)

        return k_magnitude, theta_k, phi_k
    
    def thetaPhi2Kvector(self, theta_k, phi_k, Ekin, V0 = 0.0):
        '''
        Convert polar (theta_k) and azimuthal (phi_k) angles in degrees to a k-vector in Å^-1.
        
        Parameters
        ----------
        theta_k : float
            Polar angle in degrees.
            phi_k : float
            Azimuthal angle in degrees.
            Ekin : float
            Kinetic energy of the photoelectron in eV.
            V0 : float, optional
            Inner potential in eV. Default is 0.0 eV.
        
        Returns
        -------
        kvector : ndarray
            A 3-element array representing the k-vector in Å^-1.
        
        Examples
        --------
        >>> arpes_sim = arpes()
        >>> theta_k = 45.0
        >>> phi_k = 45.0
        >>> Ekin = 10.0  # eV
        >>> kvec = arpes_sim.thetaPhi2Kvector(theta_k, phi_k, Ekin)
        >>> print(kvec)
        [0.70710678 0.70710678 2.44948974]
        '''
        theta_k = np.radians(theta_k)
        phi_k = np.radians(phi_k)
        
        k_perp = self.angleMomentumFactor * np.sqrt(Ekin * np.cos(theta_k)**2 + V0)  # in Å^-1
        k_para = self.angleMomentumFactor * np.sqrt(Ekin) * np.sin(theta_k)  # in Å^-1

        return np.array([
            k_para * np.cos(phi_k),
            k_para * np.sin(phi_k),
            k_perp
        ])  # in Å^-1

    def draw_EmissionKvectors(self, pencentage=0.01):
        if not self.playGroundOpened:
            raise RuntimeError("Playground not opened. Please call create_Playground() first.")
        
        ax = self.axSample
        Kx = self.Kx
        Ky = self.Ky
        Kz = self.Kz

        maxKvec = self.angleMomentumFactor * np.sqrt(self.hv - self.work_func + self.V0)  # in Å^-1
        # Draw k-vectors grid
        Kstep = int(np.sqrt(1/pencentage))
        for i in range(0, Kx.shape[0], Kstep):
            for j in range(0, Kx.shape[1], Kstep):
                kvector = np.array([Kx[i,j], Ky[i,j], Kz[i,j]])
                # if np.linalg.norm(kvector) <= maxKvec:
                ax.quiver(*list(np.zeros(3)), *list(kvector), color='gray', length=np.linalg.norm(kvector) / maxKvec, normalize=True, alpha=0.1)
        
        
    
    def update_EmissionKvectors(self):
        if self.useUserDefinedKrange:
            kx = np.linspace(self.Krange[0][0], self.Krange[0][1], self.Kpoints)
            ky = np.linspace(self.Krange[1][0], self.Krange[1][1], self.Kpoints)
            Ekin = np.linspace(self.hv-self.work_func-self.Eb[0], self.hv-self.work_func-self.Eb[1], self.Epoints)
            KKx, KKy, EEk = np.meshgrid(kx, ky, Ekin, indexing='ij')
            KKz = np.sqrt( self.angleMomentumFactor**2 * (EEk + self.V0) - KKx**2 - KKy**2 )
            # KKz[KKz.imag != 0] = 0.0
            KKz = KKz.real
            self.E = EEk
            self.Kx = KKx
            self.Ky = KKy
            self.Kz = KKz
            self.Kxyz = np.array([KKx.flatten(), KKy.flatten(), KKz.flatten()])

        else:
            Ekin = np.linspace(self.hv-self.work_func+self.Eb[0], self.hv-self.work_func+self.Eb[1], self.mcpPixels['Ek'])
            kmagnitude = self.angleMomentumFactor * np.sqrt(Ekin + self.V0)  # in Å^-1
            angle = np.linspace(-self.slitAcceptedAngle+90, self.slitAcceptedAngle+90, self.mcpPixels['angle'])  # in degrees, shift by 90 degrees to make 0 degree along y direction
            angle_rad = np.radians(angle)  # in radians
            
            if self.slit == 'x':
                # then use sin(theta) = 1, phi = AA
                AA, KK = np.meshgrid(angle_rad, kmagnitude, indexing='ij')
                KKx = KK * np.cos(AA)
                KKy = KK * np.sin(AA)
                KKz = np.zeros_like(KK)
            elif self.slit == 'y':
                # then use sin(phi) = 1, theta = AA
                AA, KK = np.meshgrid(angle_rad, kmagnitude, indexing='ij')
                KKx = np.zeros_like(KK)
                KKy = KK * np.sin(AA)
                KKz = KK * np.cos(AA)
            elif self.slit == 'xy':
                angle = np.linspace(-self.slitAcceptedAngle+90, 0+90, self.mcpPixels['angle'])  # in degrees, shift by 90 degrees to make 0 degree along y direction
                angle_rad = np.radians(angle)  # in radians
                azi = np.linspace(0, 2*np.pi, self.mcpPixels['angle'])
                AA, BB, KK = np.meshgrid(angle_rad, azi, kmagnitude, indexing='ij')
                KKx = KK * np.cos(AA) * np.cos(BB)
                KKy = KK * np.sin(AA)
                KKz = KK * np.cos(AA) * np.sin(BB)
            
            self.Kxyz = self.T @ np.array([KKx.flatten(), KKy.flatten(), KKz.flatten()])
            
            dimKK = np.ndim(KK)
            if dimKK == 2:
                self.E = np.meshgrid(angle, Ekin, indexing='ij')[-1]
            elif dimKK == 3:
                self.E = np.meshgrid(angle, azi, Ekin, indexing='ij')[-1]
            else:
                raise ValueError(f"The momentum-energy cude got wrong dimension of {dimKK}, which should be 2 or 3.")
            Kxyz = self.Kxyz.reshape(3, *KKx.shape)
            
            self.Kx = Kxyz[0]
            self.Ky = Kxyz[1]
            self.Kz = Kxyz[2]

    
    def userDefinedKrange(self, Krange):
        self.useUserDefinedKrange = True
        self.Krange = Krange
        self.update_EmissionKvectors()

    def modifyEb(self, Eb):
        self.Eb = Eb
        self.update_EmissionKvectors()

    
    def draw_FermiSurface(self, cmap='viridis', cmapPos=0, FScolor='red', alpha=0.2):
        
        if self.Eb[0] > 0 or self.Eb[1] < 0:
            raise ValueError("Eb range must include 0 eV to show Fermi surface.")
        if not self.playGroundOpened:
            raise RuntimeError("Playground not opened. Please call create_Playground() first.")
        
        ax3 = self.axKspace
        fig = self.fig
        Kx = self.Kx
        Ky = self.Ky
        Kz = self.Kz
        E = self.E

        maxKvec = self.angleMomentumFactor * np.sqrt(self.hv - self.work_func + self.V0)  # in Å^-1
        
        # Draw Fermi surface (E=0)
        fermi_mask = np.isclose(E, self.hv-self.work_func, atol=(self.Eb[1]-self.Eb[0])/self.Epoints)
        if self.makeAnimation:
            ax3.scatter(Kx[fermi_mask], Ky[fermi_mask], Kz[fermi_mask], color=eval("plt.cm."+cmap)(cmapPos), s=1)
        else:
            ax3.scatter(Kx[fermi_mask], Ky[fermi_mask], Kz[fermi_mask], color=FScolor, s=1)
        if self.firstTimeDraw_sFS:
            ax3.text(0, 0, maxKvec*1.05, 'Detection Surface (Eb=0)', color='k')
            if self.makeAnimation:
                fig.colorbar(plt.cm.ScalarMappable(cmap=cmap), ax=ax3, fraction=0.02, pad=0.1, label='Detection Sequence', ticks=[0,0.5,1], format=mticker.FixedFormatter(['Start', '50%', 'End']), location='bottom')
            u = np.linspace(0, 2 * np.pi, 100) # azimuthal angle
            v = np.linspace(0, 0.5 * np.pi, 100) # polar angle
            u, v = np.meshgrid(u, v)
            x = maxKvec * np.sin(v) * np.cos(u)
            y = maxKvec * np.sin(v) * np.sin(u)
            z = maxKvec * np.cos(v)
            ax3.plot_surface(x, y, z, color='indigo', alpha=alpha)

            self.firstTimeDraw_sFS = False

# ============================================================================
# 04/32  matrixElement.py
# ============================================================================

# Created on Sun Mar 2 14:16:37 2025

# Author: Hongze Gu
# Discription: 


# The MIT License (MIT)

# Copyright © 2025 Hongze Gu, email guhongze@163.com 

# Permission is hereby granted, free of charge, to any person obtaining a copy of this software 
# and associated documentation files (the “Software”), to deal in the Software without 
# restriction, including without limitation the rights to use, copy, modify, merge, publish, 
# distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the 
# Software is furnished to do so, subject to the following conditions:

# The above copyright notice and this permission notice shall be included in all copies or 
# substantial portions of the Software.

# THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING 
# BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND 
# NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, 
# DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING 
# FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

import numpy as np
from module_guis.arpes import arpes
from scipy.special import sph_harm_y, factorial, gegenbauer
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation


class MatrixElement(arpes):
    def __init__(self, hv=6.994, light_azimuth=-45.0, light_elevation=0.0, light_roll=0.0, omega=0.0, theta=0.0, phi=0.0, light_polType='S', Pol_Chi=45.0, Pol_delta=90.0, 
                 slit='x', slitAcceptedAngle=30.0, mcpPixels={'angle':100, 'Ek':100}, work_func=4.3, V0=0, Eb=[4.3-6.994, 0], userDefined=False, Krange=[[-1.0, 1.0], [-1.0, 1.0]], Epoints=100, Kpoints=100,
                 attenuationLenghth=1.0, n=1, l=0, m=0, parallel=False, n_cores=None):
        super().__init__(hv, light_azimuth, light_elevation, light_roll, omega, theta, phi, light_polType, Pol_Chi, Pol_delta, 
                 slit, slitAcceptedAngle, mcpPixels, work_func, V0, Eb, userDefined, Krange, Epoints, Kpoints)
        
        self.PolTerm = None # Complex
        self.F_nlk = None # Real #debug
        self.Y_lm = None # Complex #debug
        self.OrbitalTerm = None # Complex
        self.MatrixElements = None # Complex 
        self.MatrixElements_pro = None # Complex 
        self.CD_signal = None # Real
        self.attenuationLenghth = attenuationLenghth
        self.a0 = 0.52917706 # Bohr radius in angstrom unit
        self.parallel = parallel
        self.n_cores = n_cores

        self.Calc_PolarizationTerm()
        self.Calc_OrbitalTerm(n, l, m)
        self.Calc_MatrixElement()

    def gaunt(self, l, m, dl, dm):
        '''
        Ryan Patrick Day prefer to avoid using the sympy library where possible, for speed reasons. These are the explicitly defined
        Gaunt coefficients required for dipole-allowed transitions (dl = +/-1) for arbitrary m,l and dm
        These have been tested against the sympy package to confirm numerical accuracy for all l,m possible
        up to l=5. This function is equivalent, for the subset of dm, dl allowed to
        sympy.physics.wigner.gaunt(l,1,l+dl,m,dm,-(m+dm))
        
        *args*:
            
            - **l**: int orbital angular momentum quantum number
            
            - **m**: int azimuthal angular momentum quantum number
            
            - **dl**: int change in l (+/-1)
            
            - **dm**: int change in azimuthal angular momentum (-1,0,1)
        
        *return*:

            - float Gaunt coefficient

        ***
        '''
        try:
            if abs(m + dm)<=(l+dl):
                if dl==1:
                    if dm == 1:
                        return (-1.)**(m+1)*np.sqrt(3*(l+m+2)*(l+m+1)/(8*np.pi*(2*l+3)*(2*l+1)))
                    elif dm == 0:
                        return (-1.)**(m)*np.sqrt(3*(l-m+1)*(l+m+1)/(4*np.pi*(2*l+3)*(2*l+1)))
                    elif dm == -1:
                        return (-1.)**(m-1)*np.sqrt(3*(l-m+2)*(l-m+1)/(8*np.pi*(2*l+3)*(2*l+1)))
                elif dl == -1:
                    if dm==1:
                        return (-1.)**(m)*np.sqrt(3*(l-m)*(l-m-1)/(8*np.pi*(2*l+1)*(2*l-1)))
                    elif dm == 0:
                        return (-1.)**(m)*np.sqrt(3*(l+m)*(l-m)/(4*np.pi*(2*l+1)*(2*l-1)))
                    elif dm == -1:
                        return (-1.)**(m)*np.sqrt(3*(l+m)*(l+m-1)/(8*np.pi*(2*l+1)*(2*l-1)))
                else:
                    return 0.0
            else:
                return 0.0
        except ValueError:
            print('Invalid entries for dipole matrix element-related Gaunt coefficients')
            print('l = {:0.4f}, m = {:0.4f}, dl = {:0.4f}, dm = {:0.4f}'.format(l,m,dl,dm))
            return 0.0

    def M(self, n, alpha, l0, m0, k, theta_k, phi_k):
        if alpha == 1 or alpha in ['x', 'X']:
            return 1/np.sqrt(2) * (self.G(n, -1, l0, m0, k, theta_k, phi_k) - self.G(n, 1, l0, m0, k, theta_k, phi_k))
        elif alpha == 2 or alpha in ['y', 'Y']:
            return 1j/np.sqrt(2) * (self.G(n, -1, l0, m0, k, theta_k, phi_k) + self.G(n, 1, l0, m0, k, theta_k, phi_k))
        elif alpha == 3 or alpha in ['z', 'Z']:
            return self.G(n, 0, l0, m0, k, theta_k, phi_k)
        else:
            raise ValueError("alpha must in (1, 2, 3) or ['x', 'y', 'z', 'X', 'Y', 'Z']")

    def G(self, n, m1, l0, m0, k, theta_k, phi_k):
        return self.g(n, m1, l0, m0, k, theta_k, phi_k, 1) + self.g(n, m1, l0, m0, k, theta_k, phi_k, -1)

    def g(self, n, m1, l0, m0, k, theta_k, phi_k, sign):
        l = l0 + sign * 1
        m = m0 + m1
        prefactor = 1j**l * (-1)**m * self.gaunt(l, -m, m1, l0-l) #gaunt(l, 1, l0, -m, m1, m0).n(64) = gaunt(l,1,l+dl,m,dm,-(m+dm)).n(64)

        return prefactor * sph_harm_y(l, m, theta_k, phi_k) * self.rho(n, l0, l, k, sign)

    def rho(self, n, l0, l, k, sign):
        
        return np.full_like(k, 1)

    def AdotM(self, n, l0, m0):
        k, theta_k, phi_k = self.kvector2ThetakPhik()
        A = self.light_PolVec_sample
        M = np.array([self.M_real(n, alpha, l0, m0, k, theta_k, phi_k) for alpha in ['x', 'y', 'z']]).T
        self.MatrixElements_pro = np.inner(A, M).reshape(*self.Kx.shape)
        

    def Calc_PolarizationTerm(self):
        '''
        polVec · (ik e_k - 1/lambda e_⊥)
        '''

        if hasattr(self, 'A_vec_grid') and self.A_vec_grid is not None:
            # Point-wise calculation with A_vec_grid for mechanical mode
            aL = np.array([0, 0, 1 / self.attenuationLenghth])
            # Use Kx, Ky, Kz directly (2D mesh), reshape A_vec_grid to match
            A_reshaped = self.A_vec_grid.reshape(-1, 3)  # (N, 3)
            Kx_flat = self.Kx.flatten()
            Ky_flat = self.Ky.flatten()
            Kz_flat = self.Kz.flatten()
            # Stack to (N, 3)
            K_flat = np.stack([Kx_flat, Ky_flat, Kz_flat], axis=-1)
            # Point-wise inner product: sum over axis=1
            PolTerm_raw = np.sum(A_reshaped * (K_flat * 1j - aL), axis=1)
            self.PolTerm = PolTerm_raw.reshape(self.Kx.shape)
        elif self.light_polType == "UP":
            Kpara = np.linalg.norm(np.cross(self.light_PropDir_sample, self.Kxyz.T), axis=1)
            Lpara = np.linalg.norm(np.cross(self.light_PropDir_sample, np.array([0, 0, 1 / self.attenuationLenghth])))
            self.PolTerm = (1j*Kpara - Lpara).reshape(*self.Kx.shape)
            # self.PolTerm_N2 = (Kpara**2 + Lpara**2).reshape(*self.Kx.shape)


        elif self.light_polType == "Iso":
            K = np.linalg.norm(self.Kxyz, axis=0)
            L = 1 / self.attenuationLenghth
            self.PolTerm = (1j*K - L).reshape(*self.Kx.shape)
            # self.PolTerm_N2 = (K**2 + L**2).reshape(*self.Kx.shape)

        else:
            aL = np.array([0,0,1 / self.attenuationLenghth])
            self.PolTerm = np.inner(self.light_PolVec_sample, (self.Kxyz.T * 1j - aL) ).reshape(*self.Kx.shape)
            # self.PolTerm_N2 = (np.abs(np.inner(self.light_PolVec_sample, (self.Kxyz.T * 1j + aL) )))**2


    def Y_real(self, l, m, theta, phi):
        '''
        A real basis of spherical harmonics Ylm.
        see https://en.wikipedia.org/wiki/Spherical_harmonics#Visualization_of_the_spherical_harmonics
        
        Y_l,m
        = i/sqrt(2) (Y^-|m|_l - (-1)^m Y^|m|_l), if m < 0
        Y^0_l, if m = 0
        1/sqrt(2) (Y^-|m|_l + (-1)^m Y^|m|_l), if m > 0
        
        = sqrt(2) (-1)^m Im[ Y^|m|_l ], if m < 0
        Y^0_l, if m = 0
        sqrt(2) (-1)^m Re[ Y^|m|_l ], if m > 0
        
        Instead of the complex orbitals described above, 
        it is common, especially in the chemistry literature, 
        to use real atomic orbitals. see https://en.wikipedia.org/wiki/Atomic_orbital

        l=0, m = 0 --> s
        
        l=1, m =-1 --> p_y
            m = 0 --> p_z
            m = 1 --> p_x

        l=2, m =-2 --> d_xy
            m =-1 --> d_yz
            m = 0 --> d_z2
            m = 1 --> d_xz
            m = 2 --> d_x2-y2
        
        l=3, m =-3 --> f_y(3x2-y2)
            m =-2 --> f_xyz
            m =-1 --> f_yz2
            m = 0 --> f_z3
            m = 1 --> f_xz2
            m = 2 --> f_z(x2-y2)
            m = 3 --> f_x(x2-3y2)


        Args:

            l: int orbital angular momentum, up to l=7 supported
            
            m: int, azimuthal angular momentum |m|<=l
            
            theta: float, angle in spherical coordinates, radian measured from the z-axis [0,pi]
            
            phi: float, angle in spherical coordinates, radian measured from the x-axis [0,2pi]

        Returns:

            Real float, value of spherical harmonic evaluated at theta,phi
        '''
        if m < 0:
            return np.sqrt(2)*(-1)**m*np.imag(sph_harm_y(l,-m,theta,phi))
        elif m == 0:
            return sph_harm_y(l,m,theta,phi)
        elif m > 0:
            return np.sqrt(2)*(-1)**m*np.real(sph_harm_y(l,m,theta,phi))
        
    def M_real(self, n, alpha, l0, m0, k, theta_k, phi_k):
        if m0 < 0:
            return np.sqrt(2)*(-1)**m0*np.imag(self.M(n, alpha, l0, -m0, k, theta_k, phi_k))
        elif m0 == 0:
            return self.M(n, alpha, l0, m0, k, theta_k, phi_k)
        elif m0 > 0:
            return np.sqrt(2)*(-1)**m0*np.real(self.M(n, alpha, l0, m0, k, theta_k, phi_k))


    def F_nl(self, n, l, K):
        """
        Calculate the radial part F_nl(k) of hydrogen atom momentum space wave function
        
        Parameters:
            n: integer 
            principal quantum number
            l: integer
            angular quantum number
            k: np.array
            magnitude of wave vector |k|
             
        Returns:
            F_nl(k): value of the radial part
        """
        # Use the analytical expression for hydrogen atom momentum space wave function
        # ψ_nl(k) ∝ (a*k)^l / (1 + a^2*k^2)^(l+2) * C_{n-l-1}^{l+1}((1-a^2*k^2)/(1+a^2*k^2))
        
        # Calculate parameter for Gegenbauer polynomial
        x = n * self.a0 * K
        t = x**2
        
        # Prefactor calculation
        prefactor = (2**l / np.sqrt(np.pi)) * (factorial(n-l-1) / factorial(n+l)) 
        prefactor *= n**2 * self.a0**(3/2) * (2**(2*l+1) * factorial(l)) / factorial(2*l+1)
        
        # Radial part
        radial_part = (-1j*x)**l / (t + 1)**(l+2)
        
        # Calculate Gegenbauer polynomial term
        alpha = l + 1
        N = n - l - 1
        
        # Use generalized Laguerre polynomial representation for Gegenbauer polynomial
        gegenbauer_term = gegenbauer(N, alpha)((t - 1) / (t + 1)) if N >= 0 else 1.0
        
        fnlk = prefactor * radial_part * gegenbauer_term
        self.F_nlk = fnlk.reshape(*self.Kx.shape) #debug
        
        return fnlk


    def Calc_OrbitalTerm(self, n, l, m):
        K, thetaK, phiK = self.kvector2ThetakPhik()
        Ylm = self.Y_real(l, m, thetaK, phiK)
        self.Y_lm = Ylm.reshape(*self.Kx.shape) #debug
        self.OrbitalTerm = (np.conj(Ylm) * self.F_nl(n, l, K)).reshape(*self.Kx.shape)
        # self.OrbitalTerm_N2 = (np.abs(np.conj(sph_harm_y(l, m, thetaK, phiK)) * self.F_nl(n, l, K)))**2
    
    def Calc_MatrixElement(self):
        self.MatrixElements = self.PolTerm * self.OrbitalTerm

    
    def draw_MatrixElement(self, cmap='magma', drawWhich='MatrixElements'):
        if not self.playGroundOpened:
            raise RuntimeError("Playground not opened. Please call create_Playground() first.")
        ax = self.axKspace
        if self.slit=='xy' or self.useUserDefinedKrange:
            colors = eval('plt.cm.'+cmap+'(np.abs(self.MatrixElements[..., -1]))') #np.log(
            ax.plot_surface(self.Kx[..., -1], self.Ky[..., -1], self.Kz[..., -1], facecolors=colors) #, rstride=1, cstride=1, linewidth=0, antialiased=True

        else:
            colors = eval('plt.cm.'+cmap+f'(np.abs(self.{drawWhich}))') #np.log(
            ax.plot_surface(self.Kx, self.Ky, self.Kz, facecolors=colors) #, rstride=1, cstride=1, linewidth=0, antialiased=True

    

    def draw_2DKxKyMaxEnergy(self, cmap='magma', drawWhich='MatrixElements'):
        '''
        Draw the 2D Kx-Ky map in the max energy contour

        Parameters
        ----------
        drawWhich: Indicate the variable to be draw. ['MatrixElements', 'F_nlk', 'Y_real', 'PolTerm', 'OrbitalTerm']
        '''
        if drawWhich not in ['MatrixElements', 'MatrixElements_pro', 'CD_signal', 'F_nlk', 'Y_real', 'PolTerm', 'OrbitalTerm', 'initialState_ME']:
            raise ValueError("Expect the string 'drawWhich' in one of ['MatrixElements', 'MatrixElements_pro', 'CD_signal', 'F_nlk', 'Y_real', 'PolTerm', 'OrbitalTerm', 'initialState_ME'].")
        
        if self.makeAnimation:
            raise ValueError("Expect the boolean 'makeAnimation' to be False.")
        
        if self.slit=='xy' or self.useUserDefinedKrange:
            plt.pcolormesh(self.Kx[..., -1], self.Ky[..., -1], eval(f'np.abs(self.{drawWhich}[..., -1])'), cmap=cmap) #np.log(
            plt.colorbar()
            # plt.savefig(f'./figures/{n}{l}{m}'+light+'.png')
            plt.show()
        elif self.slit=='x' or self.slit=='y':
            plt.pcolormesh(self.Kx, self.E, eval(f'np.abs(self.{drawWhich})'), cmap=cmap) #np.log(
            plt.colorbar()
            plt.show()
        

    def makeGeometryEffectMovie_lightRotate(self, output='GeometryEffect_lightRotation_animation.gif'):
        fig = plt.figure(figsize=(12, 6))
        ax1 = fig.add_subplot(121, projection='polar')
        ax2 = fig.add_subplot(122)

        loopNum = 2
        totalFrames = 200
        phi = np.linspace(0, loopNum * 360, totalFrames)
        phirad = np.radians(phi)
        theta = 90 / loopNum / 360 * phi
        ax1.plot(phirad, theta, linewidth=3, color='k', alpha=0.4)
        ax1.grid(True)
        self.polarRotateLight = True

        def update(f):
            ax2.clear()
            self.modify_light(light_polType='CR', light_azimuth=theta[f], light_roll=phi[f])
            self.Calc_PolarizationTerm()
            CR = np.abs(self.PolTerm)
            self.modify_light(light_polType='CL')
            self.Calc_PolarizationTerm()
            CL = np.abs(self.PolTerm)
            CD = (CL - CR) / (CL + CR)
            ax2.pcolormesh(self.Kx[..., -1], self.Ky[..., -1], CD[..., -1], cmap='RdBu')
            ax1.scatter(phirad[f], theta[f], color='c')
        ani = FuncAnimation(fig, update, frames=totalFrames, interval=50)
        ani.save(output, writer='pillow', fps=24)
        plt.show()

    def makeGeometryEffectMovie_meanFree(self, output='GeometryEffect_meanFreeLenghth_animation.gif'):
        fig = plt.figure(figsize=(12, 6))
        ax1 = fig.add_subplot(121)
        ax2 = fig.add_subplot(122)

        totalFrames = 200
        L1 = np.linspace(1e-6, 1, int(totalFrames/2))
        L2 = np.linspace(1, 100, int(totalFrames/2))
        L = np.concatenate((L1,L2))
        eL = np.exp(-1/L)

        ax1.plot(L, eL, linewidth=3, color='k', alpha=0.4)
        ax1.grid(True)
        

        def update(f):
            ax2.clear()
            self.attenuationLenghth = L[f]
            self.modify_light(light_polType='CR')
            self.Calc_PolarizationTerm()
            CR = np.abs(self.PolTerm)
            self.modify_light(light_polType='CL')
            self.Calc_PolarizationTerm()
            CL = np.abs(self.PolTerm)
            CD = (CL - CR) / (CL + CR)
            ax2.pcolormesh(self.Kx[..., -1], self.Ky[..., -1], CD[..., -1], cmap='RdBu')
            ax1.scatter(L[f], eL[f], color='c')
        
        ani = FuncAnimation(fig, update, frames=totalFrames, interval=50)
        ani.save(output, writer='pillow', fps=24)
        plt.show()


    def makeOribitalMap(self, cmap, angleMap=False):
        if not self.slit == 'xy':
            raise ValueError("self.slit must be 'xy'.")
        angle = np.linspace(-self.slitAcceptedAngle+90, self.slitAcceptedAngle+90, self.mcpPixels['angle'])  # in degrees, shift by 90 degrees to make 0 degree along y direction
        rowsMap = [0, 2, 3, 1, 8, 6, 4, 5, 7] # [S, Py, Pz, Px, Dxy, Dyz, Dz2, Dxz, Dx2-y2] --> [S, Px, Py, Pz, Dx2-y2, Dz2, Dxy, Dyz, Dxz]
        
        if angleMap:
            K, thetaK, phiK = self.kvector2ThetakPhik()
            thetaK = np.degrees(thetaK)
            fig, axs = plt.subplots(9, 4, sharex=True, sharey=True, subplot_kw={'projection': 'polar'}, figsize=[5,16])
        else:
            fig, axs = plt.subplots(9, 4, sharex=True, sharey=True, figsize=[5,16])
        row = 0
        for n in range(1,4):
            for m in range(-(n-1),n):
                l = n-1
                for col, light in enumerate(['Iso', 'UP', 'P', 'S']):
                    self.modify_light(light_polType=light)
                    self.Calc_PolarizationTerm()
                    self.Calc_OrbitalTerm(n, l, m)
                    self.Calc_MatrixElement()
                    if angleMap:
                        axs[rowsMap[row], col].pcolormesh(phiK.reshape(*self.Kx.shape)[..., -1], thetaK.reshape(*self.Ky.shape)[..., -1], np.abs(self.MatrixElements[..., -1]), cmap=cmap)
                    else:
                        axs[rowsMap[row], col].pcolormesh(self.Kx[..., -1], self.Ky[..., -1], np.abs(self.MatrixElements[..., -1]), cmap=cmap)
                
                row+=1
        plt.show()
    

    def Calc_CDsignal(self, n, l, m):
        self.modify_light(light_polType='CR')
        self.AdotM(n, l, m)
        CR = np.abs(self.MatrixElements_pro)
        self.modify_light(light_polType='CL')
        self.AdotM(n, l, m)
        CL = np.abs(self.MatrixElements_pro)
        self.CD_signal = (CL - CR) / (CL + CR)
        

    
    def draw_oribital(self):
        if not self.playGroundOpened:
            raise RuntimeError("Playground not opened. Please call create_Playground() first.")

# ============================================================================
# 05/32  integral.py
# ============================================================================

# Created on Sat Feb 27 21:15:53 2025

# Author: Hongze Gu
# Discription: This file can integrate and get the matrix element of given orbital basis. Some functions are from chinook package.


# The MIT License (MIT)

# Copyright © 2025 Hongze Gu, email guhongze@163.com 

# Permission is hereby granted, free of charge, to any person obtaining a copy of this software 
# and associated documentation files (the "Software"), to deal in the Software without 
# restriction, including without limitation the rights to use, copy, modify, merge, publish, 
# distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the 
# Software is furnished to do so, subject to the following conditions:

# The above copyright notice and this permission notice shall be included in all copies or 
# substantial portions of the Software.

# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING 
# BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND 
# NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, 
# DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING 
# FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

import numpy as np
import sys, time
import module_guis.orbital as orb
from scipy.integrate import quad
import scipy.special as sc
from multiprocessing import Pool


def gaunt(l, m, dl, dm):
    '''
    Ryan Patrick Day prefer to avoid using the sympy library where possible, for speed reasons. These are the explicitly defined
    Gaunt coefficients required for dipole-allowed transitions (dl = +/-1) for arbitrary m,l and dm
    These have been tested against the sympy package to confirm numerical accuracy for all l,m possible
    up to l=5. This function is equivalent, for the subset of dm, dl allowed to
    sympy.physics.wigner.gaunt(l,1,l+dl,m,dm,-(m+dm))
    
    *args*:
        
        - **l**: int orbital angular momentum quantum number
        
        - **m**: int azimuthal angular momentum quantum number
        
        - **dl**: int change in l (+/-1)
        
        - **dm**: int change in azimuthal angular momentum (-1,0,1)
    
    *return*:

        - float Gaunt coefficient

    ***
    '''
    try:
        if abs(m + dm) > (l + dl):
            return 0.0
            
        if dl == 1:
            if dm == 1:
                return (-1.)**(m+1) * np.sqrt(3*(l+m+2)*(l+m+1)/(8*np.pi*(2*l+3)*(2*l+1)))
            elif dm == 0:
                return (-1.)**m * np.sqrt(3*(l-m+1)*(l+m+1)/(4*np.pi*(2*l+3)*(2*l+1)))
            elif dm == -1:
                return (-1.)**(m-1) * np.sqrt(3*(l-m+2)*(l-m+1)/(8*np.pi*(2*l+3)*(2*l+1)))
        elif dl == -1:
            if dm == 1:
                return (-1.)**m * np.sqrt(3*(l-m)*(l-m-1)/(8*np.pi*(2*l+1)*(2*l-1)))
            elif dm == 0:
                return (-1.)**m * np.sqrt(3*(l+m)*(l-m)/(4*np.pi*(2*l+1)*(2*l-1)))
            elif dm == -1:
                return (-1.)**m * np.sqrt(3*(l+m)*(l+m-1)/(8*np.pi*(2*l+1)*(2*l-1)))
        else:
            return 0.0
    except ValueError:
        print('Invalid entries for dipole matrix element-related Gaunt coefficients')
        print(f'l = {l:.4f}, m = {m:.4f}, dl = {dl:.4f}, dm = {dm:.4f}')
        return 0.0


def radial_integral(Z_ind, n, l, k, accuracy):
    # used by Simon Moser, r^2
    
    integral, _ = quad(lambda r: r**3 * orb.R(Z_ind, n, l, r) * sc.spherical_jn(l, r*k), 
                      0, np.inf, epsabs=accuracy, epsrel=accuracy) # cutoff in the unit of angstrom
    return 1.0j**l * integral

def radial_integral_r3(Z_ind, n, l, k, accuracy):
    # use in chinook, r^3
    integral, _ = quad(lambda r: r**3 * orb.R(Z_ind, n, l, r) * sc.spherical_jn(l, r*k), 
                      0, np.inf, epsabs=accuracy, epsrel=accuracy) # cutoff in the unit of angstrom
    return 1.0j**l * integral


def angular_integral(mu, l, l_b, m_b): # l_b = dl + l, m_b = - (m + mu)
    m = - m_b - mu
    dl = l_b - l
    dm = mu
    integral = gaunt(l, m, dl, dm)
    return integral


def _calc_integral(args):
    '''Helper function for parallel computation''' 
    mu, b, l, m, k, theta_k, phi_k, atom_Z, orbital_basis_arr, orbital_superposition_weight, radial_integrate_accuracy = args
    
    return (orbital_superposition_weight[b] * orb.Y(l, m, theta_k, phi_k) * 
            radial_integral(atom_Z, orbital_basis_arr[b, 0], l, k, radial_integrate_accuracy) * 
            angular_integral(mu, l, orbital_basis_arr[b, 1], orbital_basis_arr[b, 2]))


def Calc_Matrix_Element(k, theta_k, phi_k, atom_Z=1, 
                       orbital_basis_arr=np.array([[3, 2, -2], [3, 2, 2]]), 
                       orbital_superposition_weight=1j*np.sqrt(0.5)*np.array([1, -1]), 
                       orbital_depth=1, mean_free_path=10, 
                       A_norm=np.array([1, 0, 0]), 
                       radial_integrate_accuracy=1e-2, 
                       parallel=False, n_cores=None):
    """
    Calculate the matrix element for a given set of orbital basis and parameters.

    Args:
        k (float): Wave vector magnitude.
        theta_k (float): Polar angle of k.
        phi_k (float): Azimuthal angle of k.
        atom_Z (int, optional): Atomic number. Default is 1.
        orbital_basis_arr (np.ndarray, optional): Array of orbital basis [n, l, m]. Default is [[3,2,-2],[3,2,2]].
        orbital_superposition_weight (np.ndarray, optional): Weights for orbital superposition. Default is 1j*sqrt(0.5)*[1,-1].
        orbital_depth (float, optional): Depth of orbital. Default is 1.
        mean_free_path (float, optional): Mean free path. Default is 10.
        A_norm (np.ndarray, optional): Normalized vector. Default is [1,0,0].
        radial_integrate_accuracy (float, optional): Accuracy for radial integration. Default is 1e-2.
        parallel (bool, optional): Use parallel computation. Default is False.
        n_cores (int, optional): Number of cores for parallel computation. Default is None.

    Returns:
        complex: Calculated matrix element.

    Example:
        >>> k = 0.1
        >>> theta_k = np.pi/4
        >>> phi_k = np.pi/2
        >>> atom_Z = 1
        >>> orbital_basis_arr = np.array([[3, 2, -2], [3, 2, 2]])
        >>> orbital_superposition_weight = 1j*np.sqrt(0.5)*np.array([1, -1])
        >>> matrix_element = Calc_Matrix_Element(k, theta_k, phi_k, atom_Z, orbital_basis_arr, orbital_superposition_weight)
        >>> print(matrix_element)
    """
    orbital_num = len(orbital_basis_arr)
    if orbital_num != len(orbital_superposition_weight):
        raise IndexError("Args. orbital_basis_arr and orbital_weight must be in the same lenghth.")
    
    # Check if all orbitals have the same angular number
    is_same_atom = all(orbital_basis_arr[i, 0] == orbital_basis_arr[0, 0] and 
                      orbital_basis_arr[i, 1] == orbital_basis_arr[0, 1] 
                      for i in range(1, orbital_num))
    
    if not is_same_atom:
        raise ValueError("We expect all the basis of orbital input share the same angular number.")
    
    angular_num = orbital_basis_arr[0, 1]
    main_num = orbital_basis_arr[0, 0]
    
    # Determine possible l values
    l_all = []
    if (angular_num - 1) >= 0:
        l_all.append(angular_num - 1)
    if (angular_num + 1) <= main_num - 1:
        l_all.append(angular_num + 1)
    if not l_all:
        l_all = [0]
    
    mu_all = [-1, 0, 1]
    integrals = []
    
    if parallel:
        try:
            # Prepare arguments for parallel computation
            args_list = []
            for mu in mu_all:
                for b in range(orbital_num):
                    for l in l_all:
                        for m in range(-l, l+1):
                            args_list.append((mu, b, l, m, k, theta_k, phi_k, 
                                             atom_Z, orbital_basis_arr, 
                                             orbital_superposition_weight, 
                                             radial_integrate_accuracy))
            
            # Compute integrals in parallel
            with Pool(n_cores) as pool:
                results = pool.map(_calc_integral, args_list)
            
            # Organize results
            results = np.array(results)
            idx = 0
            for mu in mu_all:
                count = sum(orbital_num * (2*l + 1) for l in l_all)
                mu_integrals = np.sum(results[idx:idx+count])
                integrals.append(mu_integrals)
                idx += count
        except Exception as e:
            print(f"并行计算出错，切换到串行计算: {e}")
            # Fallback to serial computation
            for mu in mu_all:
                mu_integrals = 0
                for b in range(orbital_num):
                    for l in l_all:
                        for m in range(-l, l+1):
                            term = (orbital_superposition_weight[b] * orb.Y(l, m, theta_k, phi_k) * 
                                    radial_integral(atom_Z, orbital_basis_arr[b, 0], l, k, radial_integrate_accuracy) * 
                                    angular_integral(mu, l, orbital_basis_arr[b, 1], orbital_basis_arr[b, 2]))
                            mu_integrals += term
                integrals.append(mu_integrals)
    else:
        # Serial computation
        for mu in mu_all:
            mu_integrals = 0
            for b in range(orbital_num):
                for l in l_all:
                    for m in range(-l, l+1):
                        term = (orbital_superposition_weight[b] * orb.Y(l, m, theta_k, phi_k) * 
                                radial_integral(atom_Z, orbital_basis_arr[b, 0], l, k, radial_integrate_accuracy) * 
                                angular_integral(mu, l, orbital_basis_arr[b, 1], orbital_basis_arr[b, 2]))
                        mu_integrals += term
            integrals.append(mu_integrals)
    
    matrix_element = np.exp(-orbital_depth / (2 * mean_free_path)) * np.inner(A_norm, integrals)
    return matrix_element


# 使用示例

# ============================================================================
# 06/32  Clotho.py
# ============================================================================

# Created on Sun Mar 2 14:16:37 2025

# Author: Hongze Gu
# Discription: 


# The MIT License (MIT)

# Copyright © 2025 Hongze Gu, email guhongze@163.com 

# Permission is hereby granted, free of charge, to any person obtaining a copy of this software 
# and associated documentation files (the “Software”), to deal in the Software without 
# restriction, including without limitation the rights to use, copy, modify, merge, publish, 
# distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the 
# Software is furnished to do so, subject to the following conditions:

# The above copyright notice and this permission notice shall be included in all copies or 
# substantial portions of the Software.

# THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING 
# BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND 
# NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, 
# DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING 
# FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

import numpy as np
import module_guis.integral as itg
import module_guis.orbital as obt
from module_guis.matrixElement import MatrixElement
from multiprocessing import Pool


class Clotho(MatrixElement):
    def __init__(self, hv=6.994, light_azimuth=-45.0, light_elevation=0.0, light_roll=0.0, omega=0.0, theta=0.0, phi=0.0, light_polType='S', Pol_Chi=45.0, Pol_delta=90.0, 
                 slit='xy', slitAcceptedAngle=30.0, mcpPixels={'angle':100, 'Ek':100}, work_func=4.3, V0=0, Eb=[4.3-6.994, 0], userDefined=False, Krange=[[-1.0, 1.0], [-1.0, 1.0]], Epoints=100, Kpoints=100,
                 attenuationLenghth=1.0, n=1, l=0, m=0,
                 useOrbName=True, OrbBasis=['2px', '2py', '2pz'], OrbCom={'2px':np.ones(shape=(100,100,100))*4/5, '2py':np.ones(shape=(100,100,100))*1/5, '2pz':np.ones(shape=(100,100,100))*0/3}, waitToDecompose=False, 
                 parallel=False, n_cores=None):
        super().__init__(hv, light_azimuth, light_elevation, light_roll, omega, theta, phi, light_polType, Pol_Chi, Pol_delta, 
                 slit, slitAcceptedAngle, mcpPixels, work_func, V0, Eb, userDefined, Krange, Epoints, Kpoints,
                 attenuationLenghth, n, l, m)
        
        self.initialState_ME = None
        self.OrbitalBasis = OrbBasis
        self.initialState_OrbitalComponents = OrbCom
        self.decompose = waitToDecompose
        self.orb_lm = {'s':[0,0], 
                       'px':[1,1], 'py':[1,-1], 'pz':[1,0], 
                       'dxy':[2,-2], 'dyz':[2,-1], 'dz2':[2,0], 'dxz':[2,1], 'dx2y2':[2,2], 
                       'fy3x2y2':[3,-3], 'fxyz':[3,-2], 'fyz2':[3,-1], 'fz3':[3,0], 'fxz2':[3,1], 'fzx2y2':[3,2], 'fxx23y2':[3,3]}
        self.useOrbName = useOrbName
        self.parallel = parallel
        self.n_cores = n_cores

    def _calc_orbital_term(self, nlm):
        n, l, m = nlm
        self.Calc_OrbitalTerm(n, l, m)
        return self.OrbitalTerm

    def Calc_initialStateMatrixElement(self):
        if self.decompose:
            raise ValueError("self.decompose=True. Call after 'decompose_initialState()'.")
        
        if self.useOrbName:
            orbBasis_nlm = [ [int(o[0]), self.orb_lm[o[1:]][0], self.orb_lm[o[1:]][1]] for o in self.OrbitalBasis]

        if self.parallel:
            with Pool(self.n_cores) as pool:
                orbital_terms = pool.map(self._calc_orbital_term, orbBasis_nlm)
            
            self.initialState_ME = sum(ot * self.initialState_OrbitalComponents[self.OrbitalBasis[i]] 
                                     for i, ot in enumerate(orbital_terms))
        else:
            for i, [n,l,m] in enumerate(orbBasis_nlm):
                self.Calc_OrbitalTerm(n, l, m)
                if i == 0:
                    self.initialState_ME = self.OrbitalTerm * self.initialState_OrbitalComponents[self.OrbitalBasis[i]]
                else:
                    self.initialState_ME += self.OrbitalTerm * self.initialState_OrbitalComponents[self.OrbitalBasis[i]]
        
        self.Calc_PolarizationTerm()
        self.initialState_ME *= self.PolTerm

    def Read_VASP_PBAND(self, fileName, atom_n):
        PBand_data = np.loadtxt(fileName)
        Kx = PBand_data[:,0]
        Ky = PBand_data[:,1]
        Kz = PBand_data[:,2]
        KK = PBand_data[:,3]
        E  = PBand_data[:,4]
        
        self.Kx = Kx
        self.Ky = Ky
        self.Kz = Kz
        self.Kxyz = np.array([Kx.flatten(), Ky.flatten(), Kz.flatten()])
        self.KK = KK
        self.E = E

        n = int(atom_n)
        self.OrbitalBasis = [f'{n}s', f'{n}py', f'{n}pz', f'{n}px', f'{n}dxy', f'{n}dyz', f'{n}dz2', f'{n}dxz', f'{n}dx2y2']

        OrbCom = {}
        for i, j in enumerate(range(5,14)):
            OrbCom[self.OrbitalBasis[i]] = PBand_data[:, j]
        self.initialState_OrbitalComponents = OrbCom

    def Simulation_ARPES_forVASP_PBAND(self):
        np.savetxt('./data/K.txt', self.KK)
        np.savetxt('./data/E.txt', self.E)
        np.savetxt('./data/M.txt', np.abs(self.initialState_ME)**2)

    def decompose_initialState(self):
        pass

# ============================================================================
# 07/32  clotho_gui/shared/paths.py
# ============================================================================

"""
Centralised file-system paths for clotho_gui.

All GUI-side modules used to define ``MEASUREMENTS_FILE =
"data/measurements_config.json"`` as a *relative* path.  This had
two problems:

  1. **CWD-dependent**: the resolved file changed depending on
     whether the user launched the GUI from the repo root
     (``python clotho_gui/main_gui.py``) or from inside
     ``clotho_gui/`` (``python gui.py``).  The two resolutions
     pointed to **different files** on disk, so a user editing
     the JSON in their IDE would not see the GUI's live changes
     and vice versa.

  2. **Drift across modules**: four different modules
     (``measurement_manager``, ``simulation``, ``fitting_gui``,
     ``utils/json_handler``) each redeclared the same relative
     string, so they could silently drift out of sync.

This module fixes both by computing the absolute path **relative
to the package root** (``clotho_gui/``), not relative to the
current working directory.  Every consumer imports
:data:`MEASUREMENTS_FILE_PATH` from here, so all writers point at
the same file regardless of how the GUI is launched.
"""

import os

# This file lives at ``clotho_gui/shared/paths.py``.  The package
# root is two levels up: ``clotho_gui/``.  All GUI-side data
# (measurements_config.json, M_cache/, A_cache/, ...) lives in
# ``clotho_gui/data/``.
_PACKAGE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_DATA_DIR = os.path.join(_PACKAGE_ROOT, "data")
_MEASUREMENTS_FILE = os.path.join(_DATA_DIR, "measurements_config.json")

# Public re-exports
DATA_DIR = _DATA_DIR
MEASUREMENTS_FILE_PATH = _MEASUREMENTS_FILE


def ensure_data_dir() -> str:
    """Make sure ``clotho_gui/data/`` exists; return its absolute path."""
    os.makedirs(_DATA_DIR, exist_ok=True)
    return _DATA_DIR

# ============================================================================
# 08/32  clotho_gui/shared/config.py
# ============================================================================

"""
Thread-safe central configuration store with event/callback system.
All modules subscribe to parameters they care about and get notified when those parameters change.
"""
from typing import Any, Callable, Dict, List
import threading


class SharedConfig:
    """
    Singleton central configuration store for inter-module communication.
    Thread-safe with lock-protected access.
    """
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True

        self._data: Dict[str, Any] = {}
        self._subscribers: Dict[str, List[Callable]] = {}
        self._lock = threading.Lock()

    # --- Data Access ---
    def set(self, key: str, value: Any, notify: bool = True) -> None:
        """Set a configuration value. Optionally notify subscribers."""
        with self._lock:
            self._data[key] = value
        if notify:
            self.notify(key, value)

    def get(self, key: str, default: Any = None) -> Any:
        """Get a configuration value. Returns default if key not found."""
        with self._lock:
            return self._data.get(key, default)

    def get_all(self) -> Dict[str, Any]:
        """Get a copy of all configuration data."""
        with self._lock:
            return dict(self._data)

    # --- Subscription System ---
    def subscribe(self, key: str, callback: Callable[[Any], None]) -> None:
        """Subscribe to a key. Callback is called when key changes."""
        with self._lock:
            if key not in self._subscribers:
                self._subscribers[key] = []
            if callback not in self._subscribers[key]:
                self._subscribers[key].append(callback)

    def unsubscribe(self, key: str, callback: Callable) -> None:
        """Unsubscribe a callback from a key."""
        with self._lock:
            if key in self._subscribers:
                self._subscribers[key].remove(callback)

    def notify(self, key: str, value: Any) -> None:
        """Notify all subscribers of a key change."""
        with self._lock:
            callbacks = list(self._subscribers.get(key, []))
        for cb in callbacks:
            try:
                cb(value)
            except Exception as e:
                print(f"Callback error for {key}: {e}")

    # --- Bulk Operations ---
    def update(self, data: Dict[str, Any], notify: bool = True) -> None:
        """Bulk update multiple keys."""
        with self._lock:
            self._data.update(data)
        if notify:
            for key, value in data.items():
                self.notify(key, value)

    # --- Module Registration ---
    def register_module(self, module_name: str) -> None:
        """Track which modules are active."""
        self.set(f"module_active_{module_name}", True, notify=False)

    def unregister_module(self, module_name: str) -> None:
        """Unregister a module."""
        self.set(f"module_active_{module_name}", False, notify=False)

    # --- Cross-Module Data Passing ---
    def send_data(self, target_module: str, data_key: str, data: Any) -> None:
        """Send data to a specific module via config key."""
        self.set(f"data_to_{target_module}_{data_key}", data)

    def request_data(self, source_module: str, data_key: str) -> Any:
        """Request data from another module via config key."""
        return self.get(f"data_from_{source_module}_{data_key}")

    # --- Clear ---
    def clear(self) -> None:
        """Clear all configuration data."""
        with self._lock:
            self._data.clear()
            self._subscribers.clear()

# ============================================================================
# 09/32  clotho_gui/shared/events.py
# ============================================================================

"""
Event system for module-to-module communication via publish-subscribe pattern.
"""
from enum import Enum, auto
from typing import Callable, Dict, List
from dataclasses import dataclass
from datetime import datetime


class EventType(Enum):
    """Event types for inter-module communication."""
    # Measurement events
    MEASUREMENT_CREATED = auto()
    MEASUREMENT_UPDATED = auto()
    MEASUREMENT_DELETED = auto()
    MEASUREMENT_SELECTED = auto()

    # Geometry events
    GEOMETRY_CHANGED = auto()
    LIGHT_PARAMS_CHANGED = auto()
    SAMPLE_ROTATION_CHANGED = auto()
    SAMPLE_ROTATION_FOR_preview = auto()

    # Simulation events
    SIMULATION_STARTED = auto()
    SIMULATION_PROGRESS = auto()
    SIMULATION_COMPLETED = auto()
    SIMULATION_FAILED = auto()

    # Visualization events
    VISUALIZATION_UPDATE_REQUESTED = auto()
    KSPACE_UPDATE_REQUESTED = auto()
    KSPACE_UPDATE = auto()
    PREVIEW_REQUESTED = auto()
    PLAYGROUND_CONFIG_CHANGED = auto()


@dataclass
class Event:
    """Event container with type, source, timestamp and data."""
    event_type: EventType
    source_module: str
    data: dict = None
    timestamp: datetime = None

    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()
        if self.data is None:
            self.data = {}


class EventBus:
    """
    Singleton event bus for publish-subscribe inter-module communication.
    Modules can publish events and subscribe to specific event types.
    """
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._handlers: Dict[EventType, List[Callable]] = {}
            cls._instance._global_handlers: List[Callable] = []
        return cls._instance

    def subscribe(self, event_type: EventType, handler: Callable[[Event], None]) -> None:
        """Subscribe to a specific event type."""
        if event_type not in self._handlers:
            self._handlers[event_type] = []
        if handler not in self._handlers[event_type]:
            self._handlers[event_type].append(handler)

    def unsubscribe(self, event_type: EventType, handler: Callable) -> None:
        """Unsubscribe from a specific event type."""
        if event_type in self._handlers:
            self._handlers[event_type].remove(handler)

    def subscribe_all(self, handler: Callable[[Event], None]) -> None:
        """Subscribe to all events."""
        if handler not in self._global_handlers:
            self._global_handlers.append(handler)

    def unsubscribe_all(self, handler: Callable) -> None:
        """Unsubscribe from all events."""
        if handler in self._global_handlers:
            self._global_handlers.remove(handler)

    def publish(self, event: Event) -> None:
        """Publish an event to all subscribers."""
        # Type-specific handlers
        for handler in self._handlers.get(event.event_type, []):
            try:
                handler(event)
            except Exception as e:
                print(f"Event handler error for {event.event_type.name}: {e}")

        # Global handlers
        for handler in self._global_handlers:
            try:
                handler(event)
            except Exception as e:
                print(f"Global event handler error: {e}")

    def create_event(self, event_type: EventType, source_module: str, data: dict = None) -> Event:
        """Factory method to create an event."""
        return Event(event_type, source_module, data=data)

    def clear(self) -> None:
        """Clear all handlers."""
        self._handlers.clear()
        self._global_handlers.clear()

# ============================================================================
# 10/32  clotho_gui/shared/models.py
# ============================================================================

"""
Data models for the Clotho GUI system.
"""
from dataclasses import dataclass, field
from typing import Optional, Dict, Any, List


@dataclass
class LightParameters:
    """Light source and sample geometry parameters."""
    hv: float = 6.994
    light_azimuth: float = -45.0
    light_elevation: float = 0.0
    light_roll: float = 0.0
    light_polType: str = 'P'
    Pol_Chi: float = 45.0
    Pol_delta: float = 90.0
    slit: str = 'x'
    omega: float = 0.0
    theta: float = 0.0
    phi: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            'hv': self.hv,
            'light_azimuth': self.light_azimuth,
            'light_elevation': self.light_elevation,
            'light_roll': self.light_roll,
            'light_polType': self.light_polType,
            'Pol_Chi': self.Pol_Chi,
            'Pol_delta': self.Pol_delta,
            'slit': self.slit,
            'omega': self.omega,
            'theta': self.theta,
            'phi': self.phi,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> 'LightParameters':
        return cls(**{k: v for k, v in d.items() if k in cls.__annotations__})


@dataclass
class MappingParameters:
    """Parameters for angle/deflector mapping in ARPES measurement."""
    # Mechanical mapping params (slit='x' or 'y')
    angle_start: float = -15.0
    angle_end: float = 15.0
    angle_step: float = 1.0
    # Deflector mapping params (slit='xy')
    deflect_start: float = -12.0
    deflect_end: float = 12.0
    deflect_step: float = 1.0
    # Energy params
    Eb_start: float = -1.0
    Eb_end: float = 0.1
    Eb_step: float = 0.01
    # Work function
    work_func: float = 4.3
    # Analyzer slit acceptance angle (degrees)
    slit_angle: float = 30.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            'angle_start': self.angle_start,
            'angle_end': self.angle_end,
            'angle_step': self.angle_step,
            'deflect_start': self.deflect_start,
            'deflect_end': self.deflect_end,
            'deflect_step': self.deflect_step,
            'Eb_start': self.Eb_start,
            'Eb_end': self.Eb_end,
            'Eb_step': self.Eb_step,
            'work_func': self.work_func,
            'slit_angle': self.slit_angle,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> 'MappingParameters':
        return cls(**{k: v for k, v in d.items() if k in cls.__annotations__})


@dataclass
class ExternalDataParameters:
    """External data configuration for user_defined_range measurement mode.

    Supports three data types:
    - "direct_kxkykzk": User provides Kx, Ky, Kz points + orbital vectors + orbital basis
    - "kxky_energy": User provides Kx, Ky + Eb, Kz calculated via energy conservation
    - "vasp_pband": Standard VASP PBAND format with Kx,Ky,Kz,E and orbital components
    """
    # Data mode: "none", "direct_kxkykzk", "kxky_energy", "vasp_pband"
    data_mode: str = "none"

    # Type 1: Direct KxKyKz import
    kxkykz_file: Optional[str] = None
    kxkykz_format: str = "txt"
    orbital_vector_file: Optional[str] = None
    orbital_vector_format: str = "txt"
    orbital_basis_file: Optional[str] = None

    # Type 2: KxKyEb (single file with Kx, Ky, Eb, and optional Intensity)
    # Structure: (Kx, Ky, Eb) or (Kx, Ky, Eb, Intensity)
    kxkyeb_file: Optional[str] = None
    kxkyeb_format: str = "txt"
    has_intensity: bool = False
    # Orbital files for kxkyeb mode
    kxkyeb_orbital_vector_file: Optional[str] = None
    kxkyeb_orbital_basis_file: Optional[str] = None

    # Type 3: VASP PBAND
    vasp_pband_file: Optional[str] = None
    vasp_atom_n: int = 1

    # Custom orbital basis order (comma-separated, e.g., "s,px,py,pz,dxy,dyz,dz2,dxz,dx2-y2")
    # If None, use default VASP PBAND order
    custom_basis_order: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            'data_mode': self.data_mode,
            'kxkykz_file': self.kxkykz_file,
            'kxkykz_format': self.kxkykz_format,
            'orbital_vector_file': self.orbital_vector_file,
            'orbital_vector_format': self.orbital_vector_format,
            'orbital_basis_file': self.orbital_basis_file,
            'kxkyeb_file': self.kxkyeb_file,
            'kxkyeb_format': self.kxkyeb_format,
            'has_intensity': self.has_intensity,
            'kxkyeb_orbital_vector_file': self.kxkyeb_orbital_vector_file,
            'kxkyeb_orbital_basis_file': self.kxkyeb_orbital_basis_file,
            'vasp_pband_file': self.vasp_pband_file,
            'vasp_atom_n': self.vasp_atom_n,
            'custom_basis_order': self.custom_basis_order,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> 'ExternalDataParameters':
        return cls(**{k: v for k, v in d.items() if k in cls.__annotations__})


@dataclass
class BoundExternalMesh:
    """External mesh data bound to a measurement (mode-agnostic).

    Lets the user attach a fully user-defined (Kx, Ky, Eb, I_exp) phase
    space to *any* measurement — most importantly a `simulation_lab`
    measurement that otherwise would have to live with internally
    generated K grids.

    Required meshes (all shape-checked at bind time):
        kx_mesh_file         : 1D array, length Nx   (Kx axis)
        ky_mesh_file         : 1D array, length Ny   (Ky axis)
        eb_mesh_file         : 1D array, length NEb  (Eb axis)
        intensity_mesh_file  : 3D array, shape (Nx, Ny, NEb)  — measured ARPES intensity
                              (also accepted: 1D flattened of length Nx*Ny*NEb)

    Optional meshes:
        orbital_vec_mesh_file  : 4D (Nx, Ny, NEb, O), 3D (Nx, Ny, O),
                                 2D (Nx*Ny*NEb, O) or 1D (O,) — orbital weights
        orbital_vec_basis_file : text file, one basis label per line
                                 (e.g. "4s", "4px", ..., "4dx2-y2")

    The mesh *files* are not stored — only paths + last validated
    shape metadata. The actual arrays are loaded on demand from the
    paths when fitting or previewing.
    """
    # --- Required files ---
    kx_mesh_file: Optional[str] = None
    ky_mesh_file: Optional[str] = None
    eb_mesh_file: Optional[str] = None
    intensity_mesh_file: Optional[str] = None

    # Format hint per file: "npy", "npz", "txt", "csv"
    kx_mesh_format: str = "npy"
    ky_mesh_format: str = "npy"
    eb_mesh_format: str = "npy"
    intensity_mesh_format: str = "npy"

    # --- Optional files ---
    orbital_vec_mesh_file: Optional[str] = None
    orbital_vec_mesh_format: str = "npy"
    orbital_vec_basis_file: Optional[str] = None

    # --- Interpolation method onto Measurement grid (Step 9) ---
    # One of "linear" (default), "nearest", "cubic". See
    # ``clotho_gui.utils.regrid.SUPPORTED_METHODS``.
    interp_method: str = "linear"

    # --- Binding state (set by validation; persisted) ---
    is_bound: bool = False
    cached_nx: int = 0
    cached_ny: int = 0
    cached_neb: int = 0
    cached_n_orbital: int = 0
    cached_total_points: int = 0
    cached_target_shape: List[int] = field(default_factory=list)
    cached_axes_form: str = ""
    cached_intensity_shape: List[int] = field(default_factory=list)
    cached_orbital_vec_shape: List[int] = field(default_factory=list)
    cached_basis_labels: List[str] = field(default_factory=list)
    last_validated_at: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            'kx_mesh_file': self.kx_mesh_file,
            'ky_mesh_file': self.ky_mesh_file,
            'eb_mesh_file': self.eb_mesh_file,
            'intensity_mesh_file': self.intensity_mesh_file,
            'kx_mesh_format': self.kx_mesh_format,
            'ky_mesh_format': self.ky_mesh_format,
            'eb_mesh_format': self.eb_mesh_format,
            'intensity_mesh_format': self.intensity_mesh_format,
            'orbital_vec_mesh_file': self.orbital_vec_mesh_file,
            'orbital_vec_mesh_format': self.orbital_vec_mesh_format,
            'orbital_vec_basis_file': self.orbital_vec_basis_file,
            'interp_method': self.interp_method,
            'is_bound': self.is_bound,
            'cached_nx': self.cached_nx,
            'cached_ny': self.cached_ny,
            'cached_neb': self.cached_neb,
            'cached_n_orbital': self.cached_n_orbital,
            'cached_total_points': self.cached_total_points,
            'cached_target_shape': list(self.cached_target_shape),
            'cached_axes_form': self.cached_axes_form,
            'cached_intensity_shape': list(self.cached_intensity_shape),
            'cached_orbital_vec_shape': list(self.cached_orbital_vec_shape),
            'cached_basis_labels': list(self.cached_basis_labels),
            'last_validated_at': self.last_validated_at,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> 'BoundExternalMesh':
        # Accept any subset of fields so old JSON without this entry
        # (or with missing keys) still round-trips cleanly.
        allowed = {f for f in cls.__annotations__}
        return cls(**{k: v for k, v in d.items() if k in allowed})

    def has_required_files(self) -> bool:
        """True iff every required file path is set."""
        return all([
            self.kx_mesh_file,
            self.ky_mesh_file,
            self.eb_mesh_file,
            self.intensity_mesh_file,
        ])


@dataclass
class BoundExternalSpectral:
    """External spectral function A(k, Eb) bound to a measurement.

    A binding slot for the forward Step-2 pipeline (I = A^2 * |M|^2):
    the user can attach a fully user-defined A(k, Eb) — e.g. the
    output of the new TB pipeline, or a numerically tabulated A
    from a separate simulation — to *any* measurement without going
    through the closed-form A-form dropdown.

    The A array is stored on disk; only the path + validated
    shape metadata live on the Measurement.  Validation lives in
    :mod:`clotho_gui.utils.spectral_loader` (mirror of mesh_loader).

    Required:
        a_mesh_file: 3D array of shape (Nx, Ny, NEb) — the spectral
                     function A(kx, ky, Eb).  Must be real, finite,
                     and non-negative (spectral function property).

    Optional:
        a_metadata_file: JSON sidecar written by the TB pipeline
                         (see :mod:`clotho_gui.module_guis.tb_spectral`).
                         Holds crystal + Σ form + parameters + basis
                         labels.  Loaded on demand; not shape-checked.

    The A *file* is not stored — only the path + last validated
    shape metadata.  Actual arrays are loaded on demand from the
    paths when computing I or previewing.
    """
    # --- Required files ---
    a_mesh_file: Optional[str] = None
    a_mesh_format: str = "npz"

    # --- Optional metadata sidecar ---
    a_metadata_file: Optional[str] = None

    # --- Interpolation method onto Measurement grid (Step 9) ---
    # One of "linear" (default), "nearest", "cubic".
    interp_method: str = "linear"

    # --- Binding state (set by validation; persisted) ---
    is_bound: bool = False
    cached_nx: int = 0
    cached_ny: int = 0
    cached_neb: int = 0
    cached_total_points: int = 0
    cached_a_shape: List[int] = field(default_factory=list)
    cached_a_min: float = 0.0
    cached_a_max: float = 0.0
    cached_metadata_form: str = ""
    cached_metadata_summary: str = ""
    last_validated_at: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            'a_mesh_file': self.a_mesh_file,
            'a_mesh_format': self.a_mesh_format,
            'a_metadata_file': self.a_metadata_file,
            'interp_method': self.interp_method,
            'is_bound': self.is_bound,
            'cached_nx': self.cached_nx,
            'cached_ny': self.cached_ny,
            'cached_neb': self.cached_neb,
            'cached_total_points': self.cached_total_points,
            'cached_a_shape': list(self.cached_a_shape),
            'cached_a_min': float(self.cached_a_min),
            'cached_a_max': float(self.cached_a_max),
            'cached_metadata_form': self.cached_metadata_form,
            'cached_metadata_summary': self.cached_metadata_summary,
            'last_validated_at': self.last_validated_at,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> 'BoundExternalSpectral':
        allowed = {f for f in cls.__annotations__}
        return cls(**{k: v for k, v in d.items() if k in allowed})

    def has_required_files(self) -> bool:
        """True iff the required A file path is set."""
        return bool(self.a_mesh_file)


@dataclass
class Measurement:
    """ARPES measurement configuration."""
    id: int
    name: str
    mapping_type: str = "mechanical"  # "mechanical" or "deflector"
    mode: str = "simulation_lab"  # "simulation_lab" or "user_defined_range"
    params: MappingParameters = field(default_factory=MappingParameters)
    light_params: LightParameters = field(default_factory=LightParameters)
    external_params: ExternalDataParameters = field(default_factory=ExternalDataParameters)
    bound_mesh: BoundExternalMesh = field(default_factory=BoundExternalMesh)
    # Spectral function A(k, Eb) binding (Step 2 forward I = A^2 * |M|^2)
    bound_spectral: BoundExternalSpectral = field(default_factory=BoundExternalSpectral)
    mcp_pixels: int = 100
    is_saved: bool = False
    is_simulated: bool = False
    simulation_result: Optional[str] = None
    parent_id: Optional[int] = None
    # ------------------------------------------------------------------
    # M / I cache fields (Phase 4 forward intensity workflow)
    # ------------------------------------------------------------------
    # Path to a `.npz` on disk that holds the full matrix-element
    # map M_map[Eb] together with the (Kx, Ky, Kz) grids it was
    # evaluated on. The JSON-side config never stores the array
    # itself — only the path keeps the saved-measurement file small
    # even for a 100x100x100 grid (~ 1 MB / Measurement).
    m_cache_path: Optional[str] = None
    # Path to the most recent ARPES intensity I(k, Eb) that was
    # forward-simulated using the cached M. May be the same file
    # if the user has not run the I step yet.
    i_cache_path: Optional[str] = None
    # Which spectral form and parameter vector produced the cached
    # I. Re-loaded on GUI open so the user can pick up where they
    # left off. None until the I step has been run.
    a_form_name: Optional[str] = None
    a_params: List[float] = field(default_factory=list)
    # ------------------------------------------------------------------
    # Authoritative phase-space grid (Step 9 refactor)
    # ------------------------------------------------------------------
    # The (Kx, Ky, Kz, Eb) grid that the Measurement *itself* defines
    # from `params` + `light_params` + `mapping_type` + `mode`. This
    # is the *only* grid that simulation and inverse fitting operate
    # on; external data bound to the Measurement is interpolated onto
    # this grid by `clotho_gui.utils.regrid`. The cache is invalidated
    # when any of the upstream parameters change.
    cached_kx: List[float] = field(default_factory=list)   # 1-D, length Nx
    cached_ky: List[float] = field(default_factory=list)   # 1-D, length Ny
    cached_kz: List[float] = field(default_factory=list)   # 1-D, length NEb (per-Eb scalar)
    cached_eb: List[float] = field(default_factory=list)   # 1-D, length NEb
    cached_grid_derived_at: Optional[str] = None
    cached_grid_n_points: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'name': self.name,
            'mode': self.mode,
            'mapping_type': self.mapping_type,
            'params': self.params.to_dict(),
            'light_params': self.light_params.to_dict(),
            'external_params': self.external_params.to_dict(),
            'bound_mesh': self.bound_mesh.to_dict(),
            'bound_spectral': self.bound_spectral.to_dict(),
            'mcp_pixels': self.mcp_pixels,
            'is_saved': self.is_saved,
            'is_simulated': self.is_simulated,
            'parent_id': self.parent_id,
            'm_cache_path': self.m_cache_path,
            'i_cache_path': self.i_cache_path,
            'a_form_name': self.a_form_name,
            'a_params': list(self.a_params),
            # Cached authoritative phase-space grid (Step 9 refactor).
            # See ``derive_phase_space_grid``.
            'cached_kx': list(self.cached_kx),
            'cached_ky': list(self.cached_ky),
            'cached_kz': list(self.cached_kz),
            'cached_eb': list(self.cached_eb),
            'cached_grid_derived_at': self.cached_grid_derived_at,
            'cached_grid_n_points': int(self.cached_grid_n_points),
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> 'Measurement':
        params = MappingParameters.from_dict(d.get('params', {}))
        light_params = LightParameters.from_dict(d.get('light_params', {}))
        external_params = ExternalDataParameters.from_dict(d.get('external_params', {}))
        bound_mesh = BoundExternalMesh.from_dict(d.get('bound_mesh', {}))
        bound_spectral = BoundExternalSpectral.from_dict(d.get('bound_spectral', {}))
        return cls(
            id=d['id'],
            name=d['name'],
            mapping_type=d.get('mapping_type', 'mechanical'),
            mode=d.get('mode', 'simulation_lab'),
            params=params,
            light_params=light_params,
            external_params=external_params,
            bound_mesh=bound_mesh,
            bound_spectral=bound_spectral,
            mcp_pixels=d.get('mcp_pixels', 100),
            is_saved=d.get('is_saved', False),
            is_simulated=d.get('is_simulated', False),
            parent_id=d.get('parent_id'),
            m_cache_path=d.get('m_cache_path'),
            i_cache_path=d.get('i_cache_path'),
            a_form_name=d.get('a_form_name'),
            a_params=list(d.get('a_params', []) or []),
            cached_kx=list(d.get('cached_kx', []) or []),
            cached_ky=list(d.get('cached_ky', []) or []),
            cached_kz=list(d.get('cached_kz', []) or []),
            cached_eb=list(d.get('cached_eb', []) or []),
            cached_grid_derived_at=d.get('cached_grid_derived_at'),
            cached_grid_n_points=int(d.get('cached_grid_n_points', 0) or 0),
        )

    def get_data_shape(self) -> tuple:
        """
        Calculate the expected data shape for this measurement's k-space grid.
        The shape is determined by the range/step parameters, not by mapping_type.

        Returns:
            tuple: (n_rows, n_cols) for 2D display
        """
        import numpy as np

        pp = self.params

        if self.mode == 'user_defined_range':
            kx_step = pp.angle_step if pp.angle_step > 0 else 0.05
            ky_step = pp.deflect_step if pp.deflect_step > 0 else 0.05
            kx_range = np.arange(pp.angle_start, pp.angle_end + kx_step/2, kx_step)
            ky_range = np.arange(pp.deflect_start, pp.deflect_end + ky_step/2, ky_step)
        else:
            # simulation_lab mode: use angle and deflect ranges
            angle_step = pp.angle_step if pp.angle_step > 0 else 1.0
            deflect_step = pp.deflect_step if pp.deflect_step > 0 else 1.0
            kx_range = np.arange(pp.angle_start, pp.angle_end + angle_step/2, angle_step)
            ky_range = np.arange(pp.deflect_start, pp.deflect_end + deflect_step/2, deflect_step)

        return (len(ky_range), len(kx_range))

    # ------------------------------------------------------------------
    # Authoritative phase-space grid (Step 9 refactor)
    # ------------------------------------------------------------------
    def _eb_axis(self) -> "np.ndarray":
        """Materialise the 1-D Eb axis from ``params``."""
        import numpy as np
        pp = self.params
        if pp.Eb_step <= 0:
            return np.array([0.0])
        return np.arange(
            pp.Eb_start, pp.Eb_end + pp.Eb_step / 2, pp.Eb_step
        )

    def derive_phase_space_grid(
        self, force: bool = False,
    ) -> dict:
        """Return the Measurement's authoritative ``(Kx, Ky, Kz, Eb)`` grid.

        The Measurement is the *source of truth* for the ARPES
        phase-space grid. Every consumer of the binding framework
        (simulation Step 2, Phase 1 / Phase 2 inverse fitting) is
        expected to operate on this grid and to interpolate any
        external bound data (I_exp, orbital vector, spectral A)
        onto it via :mod:`clotho_gui.utils.regrid`.

        Two layouts are supported:

        * ``user_defined_range`` mode — the (Kx, Ky) 1-D axes are
          derived directly from ``params.angle_*`` and
          ``params.deflect_*``; the grid is fully specified without
          running the M-calculation pipeline.
        * ``simulation_lab`` mode — the per-Eb (Kx, Ky) plane depends
          on the ARPES geometry transformation
          (``SimulationModule._generate_kspace_from_measurement``).
          If the M cache is available on disk
          (``self.m_cache_path``), the cached per-Eb K-plane is
          re-loaded and a representative 1-D ``kx``/``ky`` axis is
          derived (one slice); otherwise the function falls back to
          the 1-D ``params.angle_*``/``deflect_*`` ranges.

        The cache (``cached_kx``/``cached_ky``/``cached_kz``/
        ``cached_eb``) is consulted on entry and rewritten on exit
        so subsequent calls are O(1).

        Args:
            force: if True, ignore the cache and re-derive from
                ``params`` + ``light_params``.

        Returns:
            dict with keys:
                * ``kx`` — 1-D ndarray, length ``Nx``
                * ``ky`` — 1-D ndarray, length ``Ny``
                * ``kz`` — 1-D ndarray, length ``NEb`` (one scalar
                  Kz per Eb slice — the dominant value at the BZ
                  centre; for ``user_defined_range`` Kz is computed
                  from energy conservation).
                * ``eb`` — 1-D ndarray, length ``NEb``
                * ``shape`` — ``(Nx, Ny, NEb)`` tuple, ``(0, 0, 0)``
                  if the grid is empty.
        """
        import numpy as np

        # Use the cache if it is populated and force=False.
        if (
            not force
            and self.cached_eb
            and self.cached_kx
            and self.cached_ky
        ):
            return {
                "kx": np.asarray(self.cached_kx, dtype=float),
                "ky": np.asarray(self.cached_ky, dtype=float),
                "kz": np.asarray(self.cached_kz, dtype=float),
                "eb": np.asarray(self.cached_eb, dtype=float),
                "shape": (
                    len(self.cached_kx),
                    len(self.cached_ky),
                    len(self.cached_eb),
                ),
            }

        eb = self._eb_axis()
        if eb.size == 0:
            return {
                "kx": np.array([]), "ky": np.array([]),
                "kz": np.array([]), "eb": np.array([]),
                "shape": (0, 0, 0),
            }

        # 1-D Kx / Ky axis from params.
        pp = self.params
        if self.mode == "user_defined_range":
            kx_step = pp.angle_step if pp.angle_step > 0 else 0.05
            ky_step = pp.deflect_step if pp.deflect_step > 0 else 0.05
            kx = np.arange(pp.angle_start, pp.angle_end + kx_step / 2, kx_step)
            ky = np.arange(pp.deflect_start, pp.deflect_end + ky_step / 2, ky_step)
        else:
            # simulation_lab: best-effort from angle/deflect ranges;
            # the M cache (if any) supplies the actual 2-D K plane.
            angle_step = pp.angle_step if pp.angle_step > 0 else 1.0
            deflect_step = pp.deflect_step if pp.deflect_step > 0 else 1.0
            kx = np.arange(
                pp.angle_start, pp.angle_end + angle_step / 2, angle_step,
            )
            ky = np.arange(
                pp.deflect_start, pp.deflect_end + deflect_step / 2, deflect_step,
            )

        # If the M cache exists, re-load its per-Eb K plane for the
        # 1-D ``kx``/``ky`` axes (this gives the *exact* sample
        # values used in M). This is critical for ``simulation_lab``
        # mode where the ArpesClass transformation distorts the
        # 1-D ``params.angle_*`` axis.
        if self.m_cache_path:
            try:
                import os
                from clotho_gui.module_guis.intensity import read_m_cache
                if os.path.exists(self.m_cache_path):
                    cache = read_m_cache(self.m_cache_path)
                    Kx_map = cache.get("Kx_map", {})
                    Ky_map = cache.get("Ky_map", {})
                    if Kx_map:
                        first_Eb = sorted(Kx_map.keys())[0]
                        Kx_slice = np.asarray(Kx_map[first_Eb])
                        Ky_slice = np.asarray(Ky_map[first_Eb])
                        if Kx_slice.ndim == 2 and Ky_slice.ndim == 2:
                            # The M cache stores per-Eb (Kx, Ky) as
                            # 2-D meshgrids.  Two layouts are
                            # possible:
                            #   - arpes.py np.meshgrid(indexing='xy')
                            #     → shape (Ny, Nx), Kx varies along
                            #       axis=1, Ky along axis=0
                            #   - tests' kx[:, None] broadcast
                            #     → shape (Nx, Ny), Kx varies along
                            #       axis=0, Ky along axis=1
                            # Detect by checking which axis of the
                            # Kx slice has the scan-axis variation
                            # (more unique values).
                            n_unique_col = len(np.unique(Kx_slice[:, 0]))
                            n_unique_row = len(np.unique(Kx_slice[0, :]))
                            if n_unique_col > n_unique_row:
                                # Kx varies along axis=0 — layout 2
                                # (shape (Nx, Ny)).
                                kx = Kx_slice[:, 0]
                                ky = Ky_slice[0, :]
                            else:
                                # Kx varies along axis=1 — layout 1
                                # (shape (Ny, Nx)).
                                kx = Kx_slice[0, :]
                                ky = Ky_slice[:, 0]
            except Exception:
                pass

        # Per-Eb Kz from energy conservation (the dominant value at
        # the BZ centre; the real Kz varies across the K plane but
        # the *central* Kz captures the spectral extent).
        kmag_factor = 0.5123167183023806
        Ekin = self.light_params.hv - self.params.work_func - eb
        K_sq = (kmag_factor ** 2) * np.maximum(Ekin, 0.0)
        # Use the BZ-centre Kx=Ky=0 as the representative Kz.
        kz = np.sqrt(np.maximum(0.0, K_sq))

        grid = {
            "kx": kx.astype(float),
            "ky": ky.astype(float),
            "kz": kz.astype(float),
            "eb": eb.astype(float),
            "shape": (kx.size, ky.size, eb.size),
        }
        # Cache for next call.
        self.cached_kx = kx.tolist()
        self.cached_ky = ky.tolist()
        self.cached_kz = kz.tolist()
        self.cached_eb = eb.tolist()
        self.cached_grid_n_points = int(kx.size * ky.size * eb.size)
        try:
            import datetime as _dt
            self.cached_grid_derived_at = _dt.datetime.now().isoformat(
                timespec="seconds"
            )
        except Exception:
            self.cached_grid_derived_at = None
        return grid

    def invalidate_phase_space_cache(self) -> None:
        """Clear the cached phase-space grid. Call this when any of
        ``params`` / ``light_params`` / ``mapping_type`` / ``mode``
        is mutated by the user."""
        self.cached_kx = []
        self.cached_ky = []
        self.cached_kz = []
        self.cached_eb = []
        self.cached_grid_n_points = 0
        self.cached_grid_derived_at = None

# ============================================================================
# 11/32  clotho_gui/shared/__init__.py
# ============================================================================

# Shared configuration and communication system for Clotho GUI
from clotho_gui.shared.config import SharedConfig
from clotho_gui.shared.events import EventBus, EventType, Event
from clotho_gui.shared.models import Measurement, LightParameters, MappingParameters

__all__ = [
    'SharedConfig',
    'EventBus', 'EventType', 'Event',
    'Measurement', 'LightParameters', 'MappingParameters',
]

# ============================================================================
# 12/32  clotho_gui/utils/regrid.py
# ============================================================================

"""
Central interpolation layer for the Clotho binding framework.

The Clotho GUI's three binding slots (`BoundExternalMesh`,
`BoundExternalSpectral`, legacy `ExternalDataParameters`) each carry
their own `(Kx, Ky, Eb)` axis arrays. The `Measurement` itself also
defines an authoritative `(Kx, Ky, Eb)` grid from its `params` and
`light_params` (the mechanical/deflector scan range).

By design the **Measurement grid is the source of truth**: simulation
and inverse fitting always operate on the Measurement's grid. Bound
data — `I_exp`, orbital vectors, spectral functions A(k, Eb) — are
*distributions* on the user's external grid; whenever the pipeline
needs them on the Measurement's grid it calls :func:`regrid_3d`.

This module is the **only** place that knows how to interpolate from
one ARPES phase-space grid to another. All consumers
(`simulation.py`, `fitting_gui.py`, future multi-pol jitters) call
through these two public functions:

* :func:`regrid_3d` — primitive, source/target axis arrays + value.
* :func:`regrid_to_measurement_grid` — convenience that pulls the
  target grid from a `Measurement` via its
  :py:meth:`Measurement.derive_phase_space_grid` method.
"""

from typing import Optional, Tuple

import numpy as np


# Public interpolation methods.
SUPPORTED_METHODS = ("linear", "nearest", "cubic")


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------
def _sort_axis_inplace_4d(
    axis: np.ndarray,
    values_4d: np.ndarray,
    axis_pos: int,
) -> Tuple[np.ndarray, np.ndarray]:
    """Sort *axis* ascending; permute the matching axis in *values_4d*.

    ``values_4d`` is expected to have shape ``(Nx, Ny, NEb, O)`` and
    ``axis_pos`` selects which leading axis of *values_4d* corresponds
    to *axis* (0, 1, or 2).
    """
    axis = np.asarray(axis, dtype=float)
    if axis.ndim != 1:
        raise ValueError(f"Axis must be 1-D, got ndim={axis.ndim}.")
    if axis.size == 0:
        raise ValueError("Axis is empty.")
    perm = np.argsort(axis, kind="stable")
    sorted_axis = axis[perm]
    sorted_values = np.take(values_4d, perm, axis=axis_pos)
    return sorted_axis, sorted_values


def _collapse_to_4d_orbital(
    values: np.ndarray,
) -> np.ndarray:
    """Promote *values* to a 4-D ``(Nx, Ny, NEb, O)`` array.

    Accepted input shapes:
        ``(O,)``            — constant orbital vector (broadcast to (1,1,1,O))
        ``(N, O)``          — flattened; treated as (N, 1, 1, O)
        ``(Nx, Ny, NEb)``   — pure scalar field; promoted to (Nx, Ny, NEb, 1)
        ``(Nx, Ny, NEb, O)``— already 4-D

    Returns:
        A 4-D ndarray with shape ``(Nx, Ny, NEb, O)``.
    """
    arr = np.asarray(values)
    ndim = arr.ndim
    if ndim == 1:
        return arr.reshape(1, 1, 1, -1)
    if ndim == 2:
        return arr.reshape(arr.shape[0], 1, 1, arr.shape[1])
    if ndim == 3:
        return arr.reshape(*arr.shape, 1)
    if ndim == 4:
        return arr
    raise ValueError(f"regrid_3d expects 1D-4D values, got ndim={ndim}.")


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------
def regrid_3d(
    src_kx: np.ndarray,
    src_ky: np.ndarray,
    src_eb: np.ndarray,
    src_values: np.ndarray,
    tgt_kx: np.ndarray,
    tgt_ky: np.ndarray,
    tgt_eb: np.ndarray,
    *,
    method: str = "linear",
    out_of_domain_fill: float = 0.0,
    fill_positive: bool = False,
) -> np.ndarray:
    """Regrid an N-D array onto a new ``(Kx, Ky, Eb)`` rectilinear grid.

    The input ``src_values`` may be 1-D ``(O,)`` (constant orbital
    vector, broadcast over all points), 2-D ``(total, O)``, 3-D
    ``(Nx, Ny, NEb)`` (scalar field, e.g. A or I), or 4-D
    ``(Nx, Ny, NEb, O)`` (per-point orbital vector). The output
    preserves the trailing shape on the target grid.

    Args:
        src_kx, src_ky, src_eb: 1-D arrays, the source axis
            coordinates. May be in any order; this function sorts
            them internally.
        src_values: array whose leading three dims align with
            ``(src_kx, src_ky, src_eb)`` in the C-order sense, plus
            an optional trailing orbital axis.
        tgt_kx, tgt_ky, tgt_eb: 1-D arrays, the target axis
            coordinates. May be a single point (``size==1``) — handled
            by the per-axis fallback to ``nearest`` below.
        method: interpolation method, one of ``"linear"`` (default),
            ``"nearest"``, ``"cubic"``.
        out_of_domain_fill: value used for query points outside the
            source domain (default ``0.0``).
        fill_positive: if True, clip the output to ``>= 0``. Useful
            for the spectral function A which must be non-negative
            (cubic interpolation can dip below zero between samples).

    Returns:
        Regridded array with shape ``(len(tgt_kx), len(tgt_ky),
        len(tgt_eb), O)`` (the trailing ``O`` is dropped when the
        input had no orbital axis). For 1-D ``src_values`` ``(O,)``
        the output is ``(O,)`` — the broadcast happens in the
        caller's downstream code.
    """
    if method not in SUPPORTED_METHODS:
        raise ValueError(
            f"Unknown interpolation method {method!r}. "
            f"Supported: {SUPPORTED_METHODS}."
        )

    src_kx = np.asarray(src_kx, dtype=float)
    src_ky = np.asarray(src_ky, dtype=float)
    src_eb = np.asarray(src_eb, dtype=float)
    tgt_kx = np.asarray(tgt_kx, dtype=float)
    tgt_ky = np.asarray(tgt_ky, dtype=float)
    tgt_eb = np.asarray(tgt_eb, dtype=float)

    if src_kx.ndim != 1 or src_ky.ndim != 1 or src_eb.ndim != 1:
        raise ValueError("Source axes must be 1-D.")
    if tgt_kx.ndim != 1 or tgt_ky.ndim != 1 or tgt_eb.ndim != 1:
        raise ValueError("Target axes must be 1-D.")
    if src_kx.size == 0 or src_ky.size == 0 or src_eb.size == 0:
        raise ValueError("Source axes must be non-empty.")
    if tgt_kx.size == 0 or tgt_ky.size == 0 or tgt_eb.size == 0:
        raise ValueError("Target axes must be non-empty.")

    # 1-D constant input short-circuit
    arr = np.asarray(src_values)
    if arr.ndim == 1:
        # Constant orbital vector — return a copy.
        out = arr.astype(float, copy=True)
        if fill_positive:
            out = np.clip(out, 0.0, None)
        return out

    # Promote to 4-D (Nx, Ny, NEb, O).
    arr4d = _collapse_to_4d_orbital(arr)
    Nx_src, Ny_src, NEb_src, n_orb = arr4d.shape
    if Nx_src != src_kx.size or Ny_src != src_ky.size or NEb_src != src_eb.size:
        raise ValueError(
            f"Source value shape {arr4d.shape[:3]} does not match "
            f"source axis sizes (kx={src_kx.size}, ky={src_ky.size}, "
            f"eb={src_eb.size})."
        )

    # Sort source axes ascending. We sort each axis on the 4-D
    # array's matching leading axis (0=kx, 1=ky, 2=eb). The trailing
    # O axis is never permuted.
    sorted_kx, vals = _sort_axis_inplace_4d(src_kx, arr4d, axis_pos=0)
    sorted_ky, vals = _sort_axis_inplace_4d(src_ky, vals, axis_pos=1)
    sorted_eb, vals_sorted = _sort_axis_inplace_4d(src_eb, vals, axis_pos=2)

    # Per-axis fallback: scipy's RegularGridInterpolator needs at
    # least 2 source samples per axis for linear, 4 for cubic. If
    # the source axis has only 1 sample, we can still interpolate
    # as long as the *target* axis also has 1 sample (the value is
    # constant along that axis, so any method returns the source
    # value). If the *target* has more than 1 point in that axis,
    # we must fall back to "nearest" so the scipy call succeeds
    # (and the result is the same constant value anyway).
    eff_method = method
    if (tgt_kx.size > 1 and sorted_kx.size < 2) or \
       (tgt_ky.size > 1 and sorted_ky.size < 2) or \
       (tgt_eb.size > 1 and sorted_eb.size < 2):
        eff_method = "nearest"
    elif eff_method == "cubic" and min(sorted_kx.size, sorted_ky.size, sorted_eb.size) < 4:
        eff_method = "linear"

    # Lazy import so this module is importable without scipy at
    # module-load time (the rest of the codebase may not need scipy).
    from scipy.interpolate import RegularGridInterpolator

    interp = RegularGridInterpolator(
        (sorted_kx, sorted_ky, sorted_eb),
        vals_sorted,
        method=eff_method,
        bounds_error=False,
        fill_value=complex(out_of_domain_fill) if np.iscomplexobj(vals_sorted)
                     else float(np.real(out_of_domain_fill)),
    )

    # Build (T, 3) query from (tgt_kx, tgt_ky, tgt_eb) using ij
    # ordering so axis 0 of the result corresponds to kx.
    KX, KY, EB = np.meshgrid(tgt_kx, tgt_ky, tgt_eb, indexing="ij")
    query = np.stack([KX.ravel(), KY.ravel(), EB.ravel()], axis=-1)
    out_flat = interp(query)  # (T, O)
    if out_flat.ndim == 1:
        # Single orbital axis edge case.
        out_flat = out_flat.reshape(-1, 1)
    out = out_flat.reshape(len(tgt_kx), len(tgt_ky), len(tgt_eb), n_orb)

    if fill_positive:
        out = np.clip(out, 0.0, None)

    # Squeeze the trailing orbital axis if the input had none.
    if n_orb == 1 and arr.ndim == 3:
        out = out[..., 0]
    return out


def regrid_to_measurement_grid(
    measurement,
    value_array: np.ndarray,
    *,
    src_kx: np.ndarray,
    src_ky: np.ndarray,
    src_eb: np.ndarray,
    method: str = "linear",
    out_of_domain_fill: Optional[float] = None,
    value_kind: str = "intensity",
) -> np.ndarray:
    """Regrid *value_array* onto *measurement*'s authoritative grid.

    The target grid is obtained from
    :py:meth:`Measurement.derive_phase_space_grid`. The default
    out-of-domain fill depends on the value kind:
        * ``"intensity"``    → ``0.0`` (no measured intensity)
        * ``"spectral"``     → ``0.0`` (no A)
        * ``"orbital_vec"``  → ``1.0 / n_orbitals`` (uniform weights)
    ``fill_positive=True`` is forced when ``value_kind == "spectral"``.

    Args:
        measurement: a :class:`clotho_gui.shared.models.Measurement`.
        value_array: array aligned with ``(src_kx, src_ky, src_eb)``.
        src_kx, src_ky, src_eb: source axes.
        method: forwarded to :func:`regrid_3d`.
        out_of_domain_fill: optional override; if None, the kind
            default is used.
        value_kind: ``"intensity"`` / ``"spectral"`` /
            ``"orbital_vec"``.

    Returns:
        Regridded array on the Measurement's grid.
    """
    if value_kind not in ("intensity", "spectral", "orbital_vec"):
        raise ValueError(
            f"Unknown value_kind {value_kind!r}; expected one of "
            f"'intensity', 'spectral', 'orbital_vec'."
        )
    grid = measurement.derive_phase_space_grid()
    if grid["shape"] == (0, 0, 0):
        raise ValueError(
            f"Measurement #{measurement.id} ({measurement.name}) has no "
            f"phase-space grid. Set angle/deflect/Eb ranges in "
            f"Measurement Manager first."
        )
    if out_of_domain_fill is None:
        if value_kind in ("intensity", "spectral"):
            out_of_domain_fill = 0.0
        else:
            n_orb = max(1, measurement.bound_mesh.cached_n_orbital or 1)
            out_of_domain_fill = 1.0 / n_orb
    fill_positive = (value_kind == "spectral")
    return regrid_3d(
        src_kx, src_ky, src_eb, value_array,
        grid["kx"], grid["ky"], grid["eb"],
        method=method,
        out_of_domain_fill=out_of_domain_fill,
        fill_positive=fill_positive,
    )

# ============================================================================
# 13/32  clotho_gui/utils/json_handler.py
# ============================================================================

"""
JSON file handler for measurements persistence.
"""
import json
import os
from typing import List, Dict, Any
from shared.models import Measurement
from shared.paths import MEASUREMENTS_FILE_PATH


class JSONHandler:
    """Handler for reading and writing measurements to JSON files."""

    # Single source of truth: shared/paths.py resolves this to an
    # absolute path under clotho_gui/data/, so the JSON file is the
    # same regardless of CWD.
    MEASUREMENTS_FILE = MEASUREMENTS_FILE_PATH

    @classmethod
    def load_measurements(cls) -> List[Measurement]:
        """Load all measurements from the JSON file."""
        if not os.path.exists(cls.MEASUREMENTS_FILE):
            return []

        with open(cls.MEASUREMENTS_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)

        return [
            Measurement.from_dict(m_data)
            for m_data in data.get('measurements', [])
        ]

    @classmethod
    def save_measurements(cls, measurements: List[Measurement]) -> None:
        """Save all measurements to the JSON file."""
        data = {
            'next_id': max([m.id for m in measurements] + [0]) + 1,
            'measurements': [m.to_dict() for m in measurements]
        }

        os.makedirs(os.path.dirname(cls.MEASUREMENTS_FILE) or '.', exist_ok=True)

        with open(cls.MEASUREMENTS_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    @classmethod
    def get_next_id(cls) -> int:
        """Get the next available measurement ID."""
        if not os.path.exists(cls.MEASUREMENTS_FILE):
            return 1

        with open(cls.MEASUREMENTS_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)

        return data.get('next_id', 1)

    @classmethod
    def load_raw(cls) -> Dict[str, Any]:
        """Load raw JSON data from file."""
        if not os.path.exists(cls.MEASUREMENTS_FILE):
            return {'next_id': 1, 'measurements': []}

        with open(cls.MEASUREMENTS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)

# ============================================================================
# 14/32  clotho_gui/utils/mesh_loader.py
# ============================================================================

"""
External mesh loader + shape consistency validator.

Used by both the measurement-manager bind dialog (to validate before
saving) and by the fitting module (to actually load the mesh arrays
into Kx/Ky/Eb/I_exp for forward evaluation).
"""

import os
import datetime
from dataclasses import dataclass, field
from typing import Optional, Tuple

import numpy as np


# ---------------------------------------------------------------------------
# Result type
# ---------------------------------------------------------------------------
@dataclass
class MeshValidationResult:
    """Outcome of a shape-consistency check on a BoundExternalMesh."""
    is_valid: bool = False
    error_message: str = ""

    nx: int = 0
    ny: int = 0
    neb: int = 0
    n_orbital: int = 0
    total_points: int = 0

    # Canonical mesh shape. Length = axes ndim.
    #   1D axes: (Nx, Ny, NEb)
    #   2D axes: (Na, Nb)
    #   3D axes: (Nx, Ny, NEb)
    target_shape: Tuple[int, ...] = ()
    # One of "1d_axes", "2d_axes", "3d_axes" — all three axes share ndim.
    # Mixed-ndim axes are rejected outright.
    axes_form: str = ""

    intensity_shape: Tuple[int, ...] = ()
    orbital_vec_shape: Tuple[int, ...] = ()
    basis_labels: list = field(default_factory=list)

    # Populated when load succeeds; usable by callers that want to
    # avoid reloading immediately after validation. Returned in the
    # shape the user actually supplied; callers can `.ravel()` if they
    # need a flat 1D view (the fitting engine does this for you).
    kx: Optional[np.ndarray] = None
    ky: Optional[np.ndarray] = None
    eb: Optional[np.ndarray] = None
    intensity: Optional[np.ndarray] = None
    orbital_vec: Optional[np.ndarray] = None


# ---------------------------------------------------------------------------
# Low-level loaders
# ---------------------------------------------------------------------------
SUPPORTED_FORMATS = ("npy", "npz", "txt", "csv")


def load_mesh_array(filepath: str, fmt: str) -> np.ndarray:
    """Load a single mesh array from disk.

    For .npz, the file is expected to contain exactly one key
    (the array is returned). If the user wants a bundle, they
    can pass the key separately via the bundle helpers below.
    """
    if not filepath:
        raise ValueError("Empty file path.")
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"File not found: {filepath}")
    fmt = (fmt or "npy").lower()
    if fmt not in SUPPORTED_FORMATS:
        raise ValueError(
            f"Unsupported format {fmt!r} for {os.path.basename(filepath)}. "
            f"Use one of {SUPPORTED_FORMATS}."
        )

    if fmt == "npy":
        return np.asarray(np.load(filepath))
    if fmt == "npz":
        archive = np.load(filepath)
        keys = archive.files
        if len(keys) == 0:
            raise ValueError(f"Empty .npz archive: {filepath}")
        # If exactly one key, return that array.
        if len(keys) == 1:
            return np.asarray(archive[keys[0]])
        # Otherwise pick the first but warn the user via the keys attribute.
        # Callers that need a specific key should use load_npz_key() instead.
        return np.asarray(archive[keys[0]])
    if fmt == "csv":
        return np.asarray(np.loadtxt(filepath, delimiter=","))
    # txt
    return np.asarray(np.loadtxt(filepath))


def load_basis_labels(filepath: str) -> list:
    """Load orbital basis labels from a text file (one label per line)."""
    if not filepath:
        raise ValueError("Empty basis file path.")
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"Basis file not found: {filepath}")
    labels = []
    with open(filepath, "r", encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            labels.append(line)
    if not labels:
        raise ValueError(f"Basis file {filepath} contains no labels.")
    return labels


# ---------------------------------------------------------------------------
# Shape validation
# ---------------------------------------------------------------------------
# Axis-name → which dim of the 3-tuple (Nx, Ny, NEb) it constrains.
# Only meaningful for 3D target_shape; for 1D/2D we only use the length
# check / shape match.
_AXIS_DIM_INDEX = {"Kx": 0, "Ky": 1, "Eb": 2}
_AXIS_DIM_LABEL = {"Kx": "Nx", "Ky": "Ny", "Eb": "NEb"}


def _check_axis(name: str, arr: np.ndarray,
                 target_shape: Tuple[int, ...], axes_ndim: int) -> None:
    """Validate a single Kx/Ky/Eb axis against ``target_shape``.

    Args:
        name: axis name ("Kx", "Ky", or "Eb").
        arr: the loaded axis array.
        target_shape: canonical mesh shape. For 1D axes this is a
                      3-tuple (Nx, Ny, NEb); for 2D axes a 2-tuple
                      (Na, Nb); for 3D axes a 3-tuple.
        axes_ndim: the actual ndim of the axis arrays (1, 2, or 3).

    The axis may be:
      - **1D** with size equal to its corresponding dim of
        ``target_shape`` (broadcast-compatible: ``arr[i, j, k] = arr[i]``
        for Kx). Only valid when ``axes_ndim == 1``.
      - **2D** with shape identical to ``target_shape`` (pointwise).
        Only valid when ``axes_ndim == 2``.
      - **3D** with shape identical to ``target_shape`` (pointwise).
        Only valid when ``axes_ndim == 3``.

    Mixed-ndim axes are rejected by the caller before reaching this
    function.
    """
    if arr.ndim not in (1, 2, 3):
        raise ValueError(
            f"{name} mesh has {arr.ndim}D shape {arr.shape}; "
            f"expected 1D, 2D, or 3D."
        )

    if arr.ndim != axes_ndim:
        if axes_ndim == 1:
            target_str = (f"1D (size {_AXIS_DIM_LABEL[name]} = "
                          f"{target_shape[_AXIS_DIM_INDEX[name]]})")
        else:
            target_str = f"{axes_ndim}D (shape {target_shape})"
        raise ValueError(
            f"{name} mesh is {arr.ndim}D with shape {arr.shape}, but "
            f"axes are {axes_ndim}D — expected {target_str}."
        )

    if arr.ndim == 1:
        target_dim_size = target_shape[_AXIS_DIM_INDEX[name]]
        if arr.size < 1:
            raise ValueError(f"{name} mesh is empty (size 0).")
        if arr.size != target_dim_size:
            raise ValueError(
                f"{name} mesh is 1D with size {arr.size}, but target "
                f"{_AXIS_DIM_LABEL[name]} = {target_dim_size} ({name} "
                f"axis must have exactly {target_dim_size} points)."
            )
        return

    # arr.ndim == 2 or 3
    if arr.shape != target_shape:
        raise ValueError(
            f"{name} mesh is {arr.ndim}D with shape {arr.shape}, but "
            f"target_shape is {target_shape} — {name} shape must match "
            f"target_shape exactly."
        )


def _check_intensity(intensity: np.ndarray,
                     target_shape: Tuple[int, ...],
                     axes_ndim: int) -> None:
    """Validate intensity mesh with strict ndim pairing.

    Args:
        intensity: the loaded intensity array.
        target_shape: canonical mesh shape. For 1D axes this is a
                      3-tuple (Nx, Ny, NEb); for 2D axes a 2-tuple
                      (Na, Nb); for 3D axes a 3-tuple.
        axes_ndim: the actual ndim of the axis arrays (1, 2, or 3).
                   Note: 1D axes produce a 3-tuple target_shape, so
                   we cannot infer axes_ndim from len(target_shape).

    Rules:
      - **1D intensity** ↔ **1D axes** (axes_ndim == 1) — shape must
        equal ``target_shape``.
      - **2D intensity** ↔ **2D axes** (axes_ndim == 2) — shape must
        equal ``target_shape``.
      - **3D intensity** ↔ **3D axes** (axes_ndim == 3) — shape must
        equal ``target_shape``.
      - **4D+ intensity**: any axes form OK — only total size must
        match the product of ``target_shape`` dims. (User is
        responsible for the higher-dim layout.)

    The strict ndim pairing for 1D/2D/3D guarantees the index
    correspondence to (Kx, Ky, Eb) is unambiguous.
    """
    if intensity.size < 1:
        raise ValueError("Intensity mesh is empty (size 0).")

    total = 1
    for d in target_shape:
        total *= d

    if intensity.ndim in (1, 2, 3):
        # Pairing rules:
        #   1D axes (axes_ndim == 1) accept 1D intensity (flat point
        #     list, size == Nx*Ny*NEb) OR 3D intensity (shape ==
        #     (Nx, Ny, NEb)). The latter is the canonical
        #     (Kx, Ky, Eb)-structured form most users will have.
        #   2D axes accept 2D intensity.
        #   3D axes accept 3D intensity.
        if axes_ndim == 1 and intensity.ndim == 1:
            if intensity.size != total:
                raise ValueError(
                    f"Intensity mesh is 1D with size {intensity.size}, "
                    f"but target total Nx*Ny*NEb = {total} (target_shape "
                    f"= {target_shape})."
                )
        elif axes_ndim == 1 and intensity.ndim == 3:
            if intensity.shape != target_shape:
                raise ValueError(
                    f"Intensity mesh is 3D with shape {intensity.shape}, "
                    f"but 1D axes imply target_shape (Nx, Ny, NEb) = "
                    f"{target_shape}. The intensity must have shape "
                    f"target_shape."
                )
        elif intensity.ndim != axes_ndim:
            raise ValueError(
                f"Intensity mesh is {intensity.ndim}D with shape "
                f"{intensity.shape}, but axes are {axes_ndim}D "
                f"(target_shape = {target_shape}). "
                f"1D axes accept 1D or 3D intensity; 2D axes accept "
                f"2D intensity; 3D axes accept 3D intensity."
            )
        else:
            # 2D / 3D intensity with matching ndim axes
            if intensity.shape != target_shape:
                raise ValueError(
                    f"Intensity mesh is {intensity.ndim}D with shape "
                    f"{intensity.shape}, but target_shape is {target_shape}. "
                    f"For {intensity.ndim}D intensity, the shape must match "
                    f"target_shape exactly so the index correspondence to "
                    f"(Kx, Ky, Eb) is unambiguous."
                )
    else:
        # 4D+ intensity: only total size check
        if intensity.size != total:
            raise ValueError(
                f"Intensity mesh size {intensity.size} does not match "
                f"target total = {total} (target_shape = {target_shape})."
            )


def _derive_target_shape_from_axes(kx: np.ndarray, ky: np.ndarray,
                                     eb: np.ndarray) -> Tuple[int, ...]:
    """Derive the canonical target_shape from the axis meshes only.

    Rules:
      - All three axes must share the **same ndim** (1, 2, or 3).
        Mixed-ndim axes are rejected outright.
      - 1D axes → ``target_shape = (kx.size, ky.size, eb.size)``.
      - 2D axes → all three must have the same shape; that shape is
        ``target_shape``.
      - 3D axes → all three must have the same shape; that shape is
        ``target_shape``.

    Raises ValueError on ndim mismatch or shape inconsistency.
    """
    ndims = [a.ndim for a in (kx, ky, eb)]
    if len(set(ndims)) > 1:
        raise ValueError(
            f"Axis meshes have mixed ndim: Kx={kx.ndim}D, "
            f"Ky={ky.ndim}D, Eb={eb.ndim}D. All axes must share "
            f"the same ndim (1, 2, or 3)."
        )
    ndim = ndims[0]
    if ndim not in (1, 2, 3):
        raise ValueError(
            f"Axis ndim is {ndim}; must be 1, 2, or 3."
        )

    if ndim == 1:
        return (int(kx.size), int(ky.size), int(eb.size))

    # 2D or 3D: require all three to have the same shape
    shapes = set(a.shape for a in (kx, ky, eb))
    if len(shapes) > 1:
        raise ValueError(
            f"{ndim}D axis meshes have inconsistent shapes: "
            f"{sorted(shapes)}."
        )
    return tuple(int(s) for s in shapes.pop())


def _check_orbital_vec(orb_vec: np.ndarray,
                        target_shape: Tuple[int, ...]
                        ) -> Tuple[int, Optional[str]]:
    """Validate an orbital-vec array against ``target_shape``.

    Returns:
        (n_orbital, error_message). On success, error_message is None
        and n_orbital is the last-dim size. On failure, n_orbital is 0
        and error_message describes the specific mismatch.

    Orbital-vec ndim rules:
      - **1D** ``(O,)``: constant across all points — valid for any
        axes form.
      - **2D** ``(total, O)``: flattened form — first dim must equal
        the product of ``target_shape`` dims. Valid for any axes form.
      - **3D** ``(Nx, Ny, O)``: Eb-independent — only valid when
        ``target_shape`` is a 3-tuple (3D axes).
      - **4D** ``(Nx, Ny, NEb, O)``: pointwise — only valid when
        ``target_shape`` is a 3-tuple (3D axes).
    """
    total = 1
    for d in target_shape:
        total *= d
    n_axes = len(target_shape)

    if orb_vec.ndim == 4:
        if n_axes != 3:
            return 0, (
                f"Orbital-vec mesh is 4D with shape {orb_vec.shape}; "
                f"the first 3 dims must match a 3D target_shape, but "
                f"target_shape = {target_shape} has {n_axes} dims."
            )
        if orb_vec.shape[:3] != target_shape:
            return 0, (
                f"Orbital-vec mesh is 4D with shape {orb_vec.shape}; "
                f"the first 3 dims must be (Nx, Ny, NEb) = "
                f"({target_shape[0]}, {target_shape[1]}, "
                f"{target_shape[2]}), but got ({orb_vec.shape[0]}, "
                f"{orb_vec.shape[1]}, {orb_vec.shape[2]})."
            )
        return int(orb_vec.shape[3]), None
    if orb_vec.ndim == 3:
        if n_axes != 3:
            return 0, (
                f"Orbital-vec mesh is 3D (Eb-independent) with shape "
                f"{orb_vec.shape}; this form requires 3D axes, but "
                f"target_shape = {target_shape} has {n_axes} dims."
            )
        if orb_vec.shape[:2] != (target_shape[0], target_shape[1]):
            return 0, (
                f"Orbital-vec mesh is 3D (Eb-independent) with shape "
                f"{orb_vec.shape}; the first 2 dims must be "
                f"(Nx, Ny) = ({target_shape[0]}, {target_shape[1]}), "
                f"but got ({orb_vec.shape[0]}, {orb_vec.shape[1]})."
            )
        return int(orb_vec.shape[2]), None
    if orb_vec.ndim == 2:
        if orb_vec.shape[0] != total:
            return 0, (
                f"Orbital-vec mesh is 2D (flattened) with shape "
                f"{orb_vec.shape}; the first dim must equal "
                f"product(target_shape) = {total}, but got "
                f"{orb_vec.shape[0]}."
            )
        return int(orb_vec.shape[1]), None
    if orb_vec.ndim == 1:
        # Constant across all points — n_orbital is the length itself.
        if orb_vec.size < 1:
            return 0, "Orbital-vec mesh is 1D but empty (size 0)."
        return int(orb_vec.size), None
    return 0, (
        f"Orbital-vec mesh has {orb_vec.ndim}D shape {orb_vec.shape}; "
        f"must be 1D (O,), 2D (total, O), 3D (Nx, Ny, O) [3D axes only], "
        f"or 4D (Nx, Ny, NEb, O) [3D axes only]."
    )


def validate_bound_mesh(mesh, *, keep_arrays: bool = True) -> MeshValidationResult:
    """
    Load every file referenced by `mesh` and check shape consistency.

    The validation flow:
      1. Load all four required meshes (Kx, Ky, Eb, Intensity).
      2. Derive the canonical ``target_shape`` from the axis meshes.
         All three axes must share the **same ndim** (1, 2, or 3).
         Mixed ndim is rejected. When 2D/3D, all three axes must have
         the same shape.
      3. Validate intensity with **strict ndim pairing**:
         - 1D intensity ↔ 1D axes
         - 2D intensity ↔ 2D axes
         - 3D intensity ↔ 3D axes
         - 4D+ intensity: any axes form OK, only total size checked
      4. Check each of Kx, Ky, Eb individually against ``target_shape``
         (1D size-match, 2D/3D pointwise). The axis ndim has already
         been verified at step 2.
      5. Check the optional orbital-vec mesh against ``target_shape``
         (1D/2D always; 3D/4D only for 3D axes). Skipped if not bound.

    Args:
        mesh: a BoundExternalMesh instance (the dataclass in
              `shared.models`).
        keep_arrays: if True (default), the loaded arrays are kept on
                     the result so the caller can use them without a
                     second disk hit. Set False to save memory.

    Returns:
        MeshValidationResult — is_valid True iff every check passed.
        On failure, error_message names the offending mesh and the
        specific dim/expected/actual values; the numeric fields are
        left at their defaults.
    """
    result = MeshValidationResult()

    # ---- Required paths present? ----
    if not mesh.has_required_files():
        missing = []
        if not mesh.kx_mesh_file: missing.append("Kx")
        if not mesh.ky_mesh_file: missing.append("Ky")
        if not mesh.eb_mesh_file: missing.append("Eb")
        if not mesh.intensity_mesh_file: missing.append("Intensity")
        result.error_message = "Missing required mesh file(s): " + ", ".join(missing)
        return result

    try:
        # ---- 1. Load all required meshes ----
        kx = load_mesh_array(mesh.kx_mesh_file, mesh.kx_mesh_format).astype(float)
        ky = load_mesh_array(mesh.ky_mesh_file, mesh.ky_mesh_format).astype(float)
        eb = load_mesh_array(mesh.eb_mesh_file, mesh.eb_mesh_format).astype(float)
        intensity = load_mesh_array(mesh.intensity_mesh_file,
                                     mesh.intensity_mesh_format).astype(float)

        # ---- 2. Derive target_shape from axes (uniform ndim required) ----
        target_shape: Tuple[int, ...] = _derive_target_shape_from_axes(
            kx, ky, eb
        )
        axes_ndim = kx.ndim  # all three axes share ndim (enforced by step 2)

        # ---- 3. Validate intensity with strict ndim pairing ----
        _check_intensity(intensity, target_shape, axes_ndim)

        # ---- 4. Check each axis individually ----
        for name, arr in (("Kx", kx), ("Ky", ky), ("Eb", eb)):
            _check_axis(name, arr, target_shape, axes_ndim)

        # ---- 5. Classify axes form for downstream use ----
        if axes_ndim == 1:
            axes_form = "1d_axes"
        elif axes_ndim == 2:
            axes_form = "2d_axes"
        else:
            axes_form = "3d_axes"

        # ---- 6. Optional orbital_vec ----
        n_orbital = 0
        orb_shape: Tuple[int, ...] = ()
        orb_vec = None
        if mesh.orbital_vec_mesh_file:
            orb_vec = load_mesh_array(mesh.orbital_vec_mesh_file,
                                      mesh.orbital_vec_mesh_format).astype(float)
            n_orbital, err = _check_orbital_vec(orb_vec, target_shape)
            if err is not None:
                raise ValueError(err)
            orb_shape = orb_vec.shape

        # ---- 7. Optional basis labels ----
        basis_labels: list = []
        if mesh.orbital_vec_basis_file:
            basis_labels = load_basis_labels(mesh.orbital_vec_basis_file)
            if n_orbital and len(basis_labels) != n_orbital:
                raise ValueError(
                    f"Basis label count {len(basis_labels)} does not match "
                    f"orbital-vec last dim n_orbital = {n_orbital}."
                )

        # ---- 8. Derived numeric fields ----
        if axes_ndim == 3:
            Nx, Ny, NEb = target_shape
        elif axes_ndim == 2:
            Nx, Ny = target_shape
            NEb = 1
        else:
            Nx, Ny, NEb = target_shape
        total = Nx * Ny * NEb

        # ---- All checks passed ----
        result.is_valid = True
        result.nx = Nx
        result.ny = Ny
        result.neb = NEb
        result.n_orbital = n_orbital
        result.total_points = total
        result.target_shape = target_shape
        result.axes_form = axes_form
        result.intensity_shape = intensity.shape
        result.orbital_vec_shape = orb_shape
        result.basis_labels = basis_labels

        if keep_arrays:
            result.kx = kx
            result.ky = ky
            result.eb = eb
            result.intensity = intensity
            result.orbital_vec = orb_vec

    except Exception as e:
        result.is_valid = False
        result.error_message = f"{type(e).__name__}: {e}"

    return result


def load_bound_mesh_arrays(mesh) -> Tuple[np.ndarray, np.ndarray, np.ndarray,
                                           np.ndarray, Optional[np.ndarray],
                                           list]:
    """
    Convenience: load + validate + return the arrays directly.

    Returns:
        (kx, ky, eb, intensity, orbital_vec or None, basis_labels list)

    Raises:
        ValueError if validation fails; the message is the reason.
    """
    res = validate_bound_mesh(mesh, keep_arrays=True)
    if not res.is_valid:
        raise ValueError(f"Bound mesh is not valid: {res.error_message}")
    return res.kx, res.ky, res.eb, res.intensity, res.orbital_vec, res.basis_labels


# ---------------------------------------------------------------------------
# Multi-measurement grid consistency (Phase 2 multi-polarization)
# ---------------------------------------------------------------------------
@dataclass
class GridConsistencyResult:
    """Outcome of a cross-measurement grid consistency check.

    For Phase 2 multi-polarization fitting, the user selects M
    measurements that share the same (Kx, Ky, Eb) phase-space grid
    but carry different polarizations. This dataclass summarizes
    whether the M meshes are mutually compatible.

    Intensity *values* are allowed to differ across measurements
    (they are the per-polarization experimental data we are
    fitting to). Only the *grid* (Kx, Ky, Eb) and the *intensity
    shape* must match.
    """
    is_compatible: bool = False
    error_message: str = ""

    n_measurements: int = 0
    ids: list = field(default_factory=list)
    total_points: int = 0
    tolerance: float = 1e-6

    # If a conflict was found, the following fields name it specifically.
    conflict_ids: list = field(default_factory=list)
    conflict_axis: str = ""  # "Kx", "Ky", "Eb", "intensity_shape",
                             # "axes_form", or "binding"
    conflict_details: str = ""

    # Populated on success; usable by the fitter without reloading.
    kx: Optional[np.ndarray] = None
    ky: Optional[np.ndarray] = None
    eb: Optional[np.ndarray] = None
    # M intensity arrays, one per measurement. Order matches ``ids``.
    intensity_per_meas: list = field(default_factory=list)
    # M orbital-vec arrays (or None), one per measurement. Order matches
    # ``ids``. The fitter can use the first non-None as the initial
    # w_i(k) guess.
    orbital_vec_per_meas: list = field(default_factory=list)


def validate_measurement_grid_compatibility(
    meshes,
    *,
    ids: Optional[list] = None,
    tolerance: float = 1e-6,
    keep_arrays: bool = True,
) -> GridConsistencyResult:
    """Verify that M bound meshes share a common (Kx, Ky, Eb) grid.

    For Phase 2 multi-polarization fitting, the user picks M
    measurements that all sample the **same phase-space grid**
    `(Kx, Ky, Eb)` but with different polarizations. This function
    is the entry gate: if the grids disagree, the multi-pol fit
    cannot proceed.

    The comparison is element-wise with ``atol=tolerance``
    (default 1e-6) on Kx, Ky, Eb. Intensity *values* may differ
    across measurements (they are the per-pol data) but
    intensity *shape* must match. The axes form (1D / 2D / 3D)
    must also match across all M meshes.

    Args:
        meshes: a non-empty list of `BoundExternalMesh` instances.
        ids: optional list of IDs or names parallel to ``meshes``,
             used in error messages. If None, the validator labels
             them as ``"measurement 0"``, ``"measurement 1"``, etc.
        tolerance: element-wise comparison tolerance for Kx / Ky /
             Eb. Default 1e-6 (absolute).
        keep_arrays: if True (default), the loaded Kx / Ky / Eb /
             intensity arrays are kept on the result so the fitter
             can use them without reloading.

    Returns:
        GridConsistencyResult — ``is_compatible`` True iff all M
        meshes pass individual validation **and** their grids are
        mutually consistent. On failure, the error message and the
        ``conflict_*`` fields name the offending measurement(s)
        and the specific axis / property that disagreed.
    """
    result = GridConsistencyResult(tolerance=tolerance)

    # ---- 1. Argument sanity ----
    if meshes is None or len(meshes) == 0:
        result.error_message = (
            "validate_measurement_grid_compatibility: at least one "
            "mesh is required."
        )
        return result
    if ids is not None and len(ids) != len(meshes):
        result.error_message = (
            f"validate_measurement_grid_compatibility: ids length "
            f"({len(ids)}) does not match meshes length "
            f"({len(meshes)})."
        )
        return result

    n = len(meshes)
    result.n_measurements = n
    if ids is None:
        ids = [f"measurement {i}" for i in range(n)]
    result.ids = list(ids)

    # ---- 2. Per-mesh validation + load ----
    loaded = []  # list of (id, MeshValidationResult, is_loaded_ok)
    for i, mesh in enumerate(meshes):
        if mesh is None:
            result.is_compatible = False
            result.conflict_ids = [ids[i]]
            result.conflict_axis = "binding"
            result.conflict_details = (
                f"{ids[i]}: mesh is None."
            )
            result.error_message = (
                f"{result.conflict_details} All measurements must "
                f"have a non-None bound mesh."
            )
            return result
        vres = validate_bound_mesh(mesh, keep_arrays=True)
        if not vres.is_valid:
            result.is_compatible = False
            result.conflict_ids = [ids[i]]
            result.conflict_axis = "binding"
            result.conflict_details = (
                f"{ids[i]} mesh is not valid: {vres.error_message}"
            )
            result.error_message = (
                f"{result.conflict_details}. Bind a valid mesh on "
                f"every measurement before running a multi-pol fit."
            )
            return result
        loaded.append((ids[i], vres))

    # ---- 3. Cross-mesh comparison ----
    ref_id, ref = loaded[0]
    ref_axes_form = ref.axes_form
    ref_kx = ref.kx
    ref_ky = ref.ky
    ref_eb = ref.eb
    ref_intensity_shape = ref.intensity_shape

    def _mismatch(field: str, a, b, atol: float) -> Optional[str]:
        """Return a human-readable mismatch reason or None."""
        if field in ("Kx", "Ky", "Eb"):
            if a.shape != b.shape:
                return (
                    f"{field} grid has shape {a.shape} but reference "
                    f"shape is {b.shape}."
                )
            if not np.allclose(a, b, atol=atol, rtol=0):
                # Find first few mismatches for the error message
                diff = np.abs(a - b)
                idx = int(np.argmax(diff))
                try:
                    unraveled = np.unravel_index(idx, a.shape)
                    loc = f"index {tuple(int(x) for x in unraveled)}"
                except Exception:
                    loc = f"flat index {idx}"
                return (
                    f"{field} grid differs from reference at {loc}: "
                    f"this={a.flat[idx] if a.size else '?'} "
                    f"ref={b.flat[idx] if b.size else '?'} "
                    f"(max abs diff = {diff.max():.3e}, "
                    f"tolerance = {atol:.1e})."
                )
            return None
        if field == "intensity_shape":
            if a != b:
                return (
                    f"intensity shape {a} does not match reference "
                    f"shape {b}."
                )
            return None
        if field == "axes_form":
            if a != b:
                return (
                    f"axes form {a!r} does not match reference "
                    f"axes form {b!r}. All measurements must use the "
                    f"same axes form (1D / 2D / 3D) for multi-pol "
                    f"fitting."
                )
            return None
        return None

    for i in range(1, n):
        this_id, this = loaded[i]
        # Axes form
        reason = _mismatch("axes_form", this.axes_form, ref_axes_form, 0)
        if reason is not None:
            result.conflict_ids = [ref_id, this_id]
            result.conflict_axis = "axes_form"
            result.conflict_details = (
                f"{this_id}: {reason} (reference = {ref_id})."
            )
            result.error_message = result.conflict_details
            return result
        # Kx / Ky / Eb
        for axis_name, ref_arr, this_arr in (
            ("Kx", ref_kx, this.kx),
            ("Ky", ref_ky, this.ky),
            ("Eb", ref_eb, this.eb),
        ):
            reason = _mismatch(axis_name, this_arr, ref_arr, tolerance)
            if reason is not None:
                result.conflict_ids = [ref_id, this_id]
                result.conflict_axis = axis_name
                result.conflict_details = (
                    f"{this_id}: {reason} (reference = {ref_id})."
                )
                result.error_message = result.conflict_details
                return result
        # Intensity shape
        reason = _mismatch(
            "intensity_shape",
            this.intensity_shape, ref_intensity_shape, 0
        )
        if reason is not None:
            result.conflict_ids = [ref_id, this_id]
            result.conflict_axis = "intensity_shape"
            result.conflict_details = (
                f"{this_id}: {reason} (reference = {ref_id})."
            )
            result.error_message = result.conflict_details
            return result

    # ---- 4. All compatible ----
    result.is_compatible = True
    result.total_points = ref.total_points
    if keep_arrays:
        result.kx = ref_kx
        result.ky = ref_ky
        result.eb = ref_eb
        result.intensity_per_meas = [v.intensity for v in (vv for _, vv in loaded)]
        result.orbital_vec_per_meas = [v.orbital_vec for v in (vv for _, vv in loaded)]
    return result


# ---------------------------------------------------------------------------
# Commit helper — update the mesh in-place with the validation cache
# ---------------------------------------------------------------------------
def commit_validation(mesh, result: MeshValidationResult) -> None:
    """
    After a successful validation, write the cached shape metadata back
    onto the mesh so the next JSON round-trip doesn't have to reload.
    """
    if not result.is_valid:
        return
    mesh.is_bound = True
    mesh.cached_nx = result.nx
    mesh.cached_ny = result.ny
    mesh.cached_neb = result.neb
    mesh.cached_n_orbital = result.n_orbital
    mesh.cached_total_points = result.total_points
    mesh.cached_target_shape = list(result.target_shape)
    mesh.cached_axes_form = result.axes_form
    mesh.cached_intensity_shape = list(result.intensity_shape)
    mesh.cached_orbital_vec_shape = list(result.orbital_vec_shape)
    mesh.cached_basis_labels = list(result.basis_labels)
    mesh.last_validated_at = datetime.datetime.now().isoformat(timespec="seconds")


def clear_binding(mesh) -> None:
    """Drop a binding (does not touch file paths, only the cached state)."""
    mesh.is_bound = False
    mesh.cached_nx = 0
    mesh.cached_ny = 0
    mesh.cached_neb = 0
    mesh.cached_n_orbital = 0
    mesh.cached_total_points = 0
    mesh.cached_target_shape = []
    mesh.cached_axes_form = ""
    mesh.cached_intensity_shape = []
    mesh.cached_orbital_vec_shape = []
    mesh.cached_basis_labels = []
    mesh.last_validated_at = None

# ============================================================================
# 15/32  clotho_gui/utils/spectral_loader.py
# ============================================================================

"""
External spectral function loader + shape / physics validator.

This module is the A(k, Eb) counterpart to
:mod:`clotho_gui.utils.mesh_loader`.  It loads and validates an A
array attached to a measurement via
:class:`clotho_gui.shared.models.BoundExternalSpectral` and caches
the shape metadata back onto the binding so subsequent JSON
round-trips don't have to reload.

Design parallels ``mesh_loader.py`` deliberately so callers can mix
and match — but the rules differ where A has different physics:

  * A must be 3-D: shape ``(Nx, Ny, NEb)`` — no 1-D / 2-D shortcut.
    A spectral function is a 3-tensor in phase space; collapsing
    any axis would be lossy in a way the intensity mesh is not.
  * A must be **finite and non-negative** everywhere (spectral
    function is a positive semi-definite density of states).
    Tiny negative numerical noise around a true zero is *not*
    tolerated here; this is a tighter rule than for intensity,
    which can be measured as a signed detector count.
  * A optional metadata sidecar (JSON) holds provenance from
    :mod:`clotho_gui.module_guis.tb_spectral` — crystal + Σ form +
    parameter values.  Loaded on demand, not shape-checked.

Functions:
  - :func:`validate_bound_spectral`    — load + check + return result
  - :func:`load_bound_spectral_arrays` — convenience: validate + return A
  - :func:`commit_validation`          — write cache back to the binding
  - :func:`clear_binding`              — drop a binding
"""

import datetime
import json
import os
from dataclasses import dataclass, field
from typing import Optional, Tuple

import numpy as np


# ---------------------------------------------------------------------------
# Result type
# ---------------------------------------------------------------------------
@dataclass
class SpectralValidationResult:
    """Outcome of a validation pass on a BoundExternalSpectral."""
    is_valid: bool = False
    error_message: str = ""

    # Shape / range
    nx: int = 0
    ny: int = 0
    neb: int = 0
    total_points: int = 0
    a_shape: Tuple[int, ...] = ()
    a_min: float = 0.0
    a_max: float = 0.0

    # Metadata (None when no JSON sidecar bound)
    has_metadata: bool = False
    metadata_form: str = ""          # e.g. "fermi_liquid" or "" for none
    metadata_summary: str = ""       # human-readable short summary

    # Populated when load succeeds and keep_arrays=True.
    A: Optional[np.ndarray] = None
    metadata: Optional[dict] = None


# ---------------------------------------------------------------------------
# Low-level loaders
# ---------------------------------------------------------------------------
SUPPORTED_FORMATS = ("npy", "npz")


def load_A_array(filepath: str, fmt: str) -> np.ndarray:
    """Load a 3-D A array from disk.

    For ``.npz`` archives, the conventional key is ``"A"``; if not
    present but there is exactly one key in the archive, that key
    is used.  This matches the layout written by
    :func:`clotho_gui.module_guis.tb_spectral.write_A`.
    """
    if not filepath:
        raise ValueError("Empty A file path.")
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"A file not found: {filepath}")
    fmt = (fmt or "npz").lower()
    if fmt not in SUPPORTED_FORMATS:
        raise ValueError(
            f"Unsupported format {fmt!r} for {os.path.basename(filepath)}. "
            f"Use one of {SUPPORTED_FORMATS}."
        )

    if fmt == "npy":
        return np.asarray(np.load(filepath))
    # fmt == "npz"
    archive = np.load(filepath, allow_pickle=True)
    keys = list(archive.files)
    if not keys:
        raise ValueError(f"Empty .npz archive: {filepath}")
    if "A" in keys:
        return np.asarray(archive["A"])
    if len(keys) == 1:
        return np.asarray(archive[keys[0]])
    raise ValueError(
        f"Multi-key .npz archive {os.path.basename(filepath)} has no "
        f"'A' key (keys = {keys}). Save the spectral function with "
        f"key 'A'."
    )


def load_metadata_json(filepath: str) -> dict:
    """Load a JSON sidecar (best-effort; never raises on bad content)."""
    if not filepath or not os.path.exists(filepath):
        return {}
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return {}


def _summarise_metadata(md: dict) -> Tuple[str, str]:
    """Pull a short human-readable summary out of a TB-pipeline metadata dict.

    Returns (form, summary).  ``form`` is the Σ form (or "" if
    absent); ``summary`` is a one-line digest of the provenance.
    """
    if not md:
        return "", ""
    sigma = md.get("sigma", {}) or {}
    form = str(sigma.get("form", "")) if isinstance(sigma, dict) else ""
    bits = []
    crystal = md.get("crystal", {}) or {}
    if isinstance(crystal, dict):
        atoms = crystal.get("atoms", [])
        if atoms:
            bits.append(
                f"{len(atoms)}-atom cell"
            )
        n_orb = crystal.get("n_orbitals")
        if n_orb:
            bits.append(f"{n_orb} orbitals")
    if form:
        params = sigma.get("params", [])
        if params:
            bits.append(f"Σ={form} {list(params)}")
        else:
            bits.append(f"Σ={form}")
    summary = ", ".join(bits)
    return form, summary


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------
def validate_bound_spectral(
    binding, *, keep_arrays: bool = True
) -> SpectralValidationResult:
    """Load + validate a BoundExternalSpectral.

    Checks:
      1. Required file path is set.
      2. A loads and is 3-D.
      3. A is finite everywhere.
      4. A is non-negative (clipped to 0 if it has tiny negative
         numerical noise around a true zero — i.e. values >= -1e-12
         are accepted and clipped; values < -1e-12 are rejected).
      5. Optional metadata JSON, if a path is set, is loaded (best
         effort — does not fail the validation).

    Args:
        binding: a :class:`BoundExternalSpectral` instance.
        keep_arrays: if True (default), the loaded A (and metadata
            dict) are kept on the result so the caller can use them
            without a second disk hit.

    Returns:
        :class:`SpectralValidationResult` — ``is_valid`` True iff
        every check passed.  On failure, ``error_message`` names the
        offending property (file missing, wrong ndim, non-finite,
        negative beyond tolerance).
    """
    result = SpectralValidationResult()

    if not binding.has_required_files():
        result.error_message = (
            "Missing required A file (set a_mesh_file before binding)."
        )
        return result

    try:
        A = load_A_array(binding.a_mesh_file, binding.a_mesh_format)
        A = np.asarray(A, dtype=float)

        # ---- 2. ndim ----
        if A.ndim != 3:
            raise ValueError(
                f"A array is {A.ndim}D with shape {A.shape}; expected "
                f"3D (Nx, Ny, NEb). Spectral function is a 3-tensor — "
                f"do not collapse any axis."
            )

        # ---- 3. finiteness ----
        if not np.all(np.isfinite(A)):
            n_bad = int(np.sum(~np.isfinite(A)))
            raise ValueError(
                f"A array has {n_bad} non-finite entries (NaN or Inf). "
                f"Clean the data before binding."
            )

        # ---- 4. non-negativity (with tolerance for numerical noise) ----
        NEG_TOL = 1e-12
        n_neg = int(np.sum(A < -NEG_TOL))
        if n_neg > 0:
            raise ValueError(
                f"A array has {n_neg} entries below -{NEG_TOL:.0e}; "
                f"spectral function must be non-negative everywhere."
            )
        if n_neg > 0 or np.any(A < 0):
            # Tiny numerical noise around a true zero — clip and continue.
            A = np.clip(A, 0.0, None)

        # ---- 5. optional metadata sidecar ----
        md: dict = {}
        if binding.a_metadata_file:
            md = load_metadata_json(binding.a_metadata_file)
        form, summary = _summarise_metadata(md)

        Nx, Ny, NEb = int(A.shape[0]), int(A.shape[1]), int(A.shape[2])
        total = Nx * Ny * NEb

        result.is_valid = True
        result.nx = Nx
        result.ny = Ny
        result.neb = NEb
        result.total_points = total
        result.a_shape = A.shape
        result.a_min = float(A.min())
        result.a_max = float(A.max())
        result.has_metadata = bool(md)
        result.metadata_form = form
        result.metadata_summary = summary
        if keep_arrays:
            result.A = A
            result.metadata = md if md else None

    except Exception as e:
        result.is_valid = False
        result.error_message = f"{type(e).__name__}: {e}"

    return result


def load_bound_spectral_arrays(binding) -> Tuple[np.ndarray, Optional[dict]]:
    """Convenience: validate + return (A, metadata or None).

    Raises:
        ValueError if validation fails; the message is the reason.
    """
    res = validate_bound_spectral(binding, keep_arrays=True)
    if not res.is_valid:
        raise ValueError(f"Bound spectral is not valid: {res.error_message}")
    return res.A, res.metadata


def recover_binding_axes(binding) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Recover the source ``(Kx, Ky, Eb)`` axes of a bound A.

    Tries in order:
      1. The ``kx``/``ky``/``eb`` keys inside the ``.npz`` archive
         (the layout written by :func:`tb_spectral.write_A`).
      2. A broadcast recovery from the 3-D ``A`` array itself
         (``A[:, 0, 0]``, ``A[0, :, 0]``, ``A[0, 0, :]``).

    The returned arrays are 1-D and ascending. This is used by the
    Step 9 interpolation layer to determine the source axes of the
    bound A.

    Raises:
        ValueError if the axes cannot be recovered.
    """
    if not binding.is_bound or not binding.a_mesh_file:
        raise ValueError("Spectral binding is not bound.")
    if binding.a_mesh_format == "npz":
        try:
            arc = np.load(binding.a_mesh_file, allow_pickle=True)
            try:
                if "kx" in arc.files and "ky" in arc.files and "eb" in arc.files:
                    return (
                        np.asarray(arc["kx"]).ravel().astype(float),
                        np.asarray(arc["ky"]).ravel().astype(float),
                        np.asarray(arc["eb"]).ravel().astype(float),
                    )
            finally:
                del arc
        except Exception:
            pass
    # Fall back to broadcast recovery from the 3-D A.
    A, _ = load_bound_spectral_arrays(binding)
    if A.ndim != 3:
        raise ValueError(
            f"Cannot recover axes from ndim={A.ndim} array; need a 3-D A."
        )
    return A[:, 0, 0].astype(float), A[0, :, 0].astype(float), A[0, 0, :].astype(float)


# ---------------------------------------------------------------------------
# Cache commit / clear
# ---------------------------------------------------------------------------
def commit_validation(binding, result: SpectralValidationResult) -> None:
    """Write the validation cache back onto the binding.

    A no-op if ``result.is_valid`` is False (caller should not
    commit a failed validation).
    """
    if not result.is_valid:
        return
    binding.is_bound = True
    binding.cached_nx = result.nx
    binding.cached_ny = result.ny
    binding.cached_neb = result.neb
    binding.cached_total_points = result.total_points
    binding.cached_a_shape = list(result.a_shape)
    binding.cached_a_min = result.a_min
    binding.cached_a_max = result.a_max
    binding.cached_metadata_form = result.metadata_form
    binding.cached_metadata_summary = result.metadata_summary
    binding.last_validated_at = datetime.datetime.now().isoformat(timespec="seconds")


def clear_binding(binding) -> None:
    """Drop a binding (does not touch file paths, only the cached state)."""
    binding.is_bound = False
    binding.cached_nx = 0
    binding.cached_ny = 0
    binding.cached_neb = 0
    binding.cached_total_points = 0
    binding.cached_a_shape = []
    binding.cached_a_min = 0.0
    binding.cached_a_max = 0.0
    binding.cached_metadata_form = ""
    binding.cached_metadata_summary = ""
    binding.last_validated_at = None


# ---------------------------------------------------------------------------
# Cross-binding consistency (A vs the cached M grid)
# ---------------------------------------------------------------------------
@dataclass
class SpectralConsistencyResult:
    """Outcome of cross-checking bound A against a reference (Kx, Ky, Eb) grid.

    The M cache written by simulation.py has a (Kx, Ky, Eb) grid of
    shape (Nx_M, Ny_M, NEb_M).  The bound A must have the *same*
    shape (same phase-space points) for I = A^2 * |M|^2 to be
    element-wise.  This dataclass records the outcome of that check
    so the GUI can surface a clear error if the user binds a TB
    output computed on a different grid than the cached M.
    """
    is_compatible: bool = False
    error_message: str = ""
    ref_shape: Tuple[int, ...] = ()
    a_shape: Tuple[int, ...] = ()


def check_spectral_matches_axes(
    binding, ref_nx: int, ref_ny: int, ref_neb: int,
    *, tolerance: float = 1e-6, ax_tolerance: float = 1e-6,
    ref_kx: Optional[np.ndarray] = None,
    ref_ky: Optional[np.ndarray] = None,
    ref_eb: Optional[np.ndarray] = None,
) -> SpectralConsistencyResult:
    """Check that a bound A is element-wise compatible with a reference grid.

    The reference grid is the (Kx, Ky, Eb) that the cached M was
    evaluated on.  Shape must match exactly; if the user also
    supplies the reference axis arrays, the corresponding axes of
    the bound A are also element-wise compared (with
    ``ax_tolerance``).

    Args:
        binding: a :class:`BoundExternalSpectral`.
        ref_nx, ref_ny, ref_neb: reference shape (cached M grid).
        tolerance: unused (kept for API parity with the mesh loader).
        ax_tolerance: element-wise axis-comparison tolerance.
        ref_kx, ref_ky, ref_eb: optional reference axis arrays.

    Returns:
        :class:`SpectralConsistencyResult` — ``is_compatible`` True
        iff shape (and, if axes are provided, values) match.
    """
    result = SpectralConsistencyResult(ref_shape=(ref_nx, ref_ny, ref_neb))
    if not binding.is_bound:
        result.error_message = "Spectral is not bound (is_bound=False)."
        return result
    if (binding.cached_nx, binding.cached_ny, binding.cached_neb) != (ref_nx, ref_ny, ref_neb):
        result.a_shape = (binding.cached_nx, binding.cached_ny, binding.cached_neb)
        result.error_message = (
            f"Bound A shape {result.a_shape} does not match reference "
            f"(cached M) shape {result.ref_shape}. The A file was "
            f"computed on a different (Kx, Ky, Eb) grid — re-run the "
            f"TB pipeline on the same grid, or rebind the cached M."
        )
        return result
    # Optional axis value check
    if ref_kx is not None or ref_ky is not None or ref_eb is not None:
        try:
            # Prefer the kx/ky/eb arrays stored alongside A in the
            # .npz (this is what tb_spectral.write_A does).  Fall
            # back to a 3-D broadcast-recovery only if the archive
            # doesn't have separate axis arrays.
            archive_kx = archive_ky = archive_eb = None
            try:
                if binding.a_mesh_format == "npz":
                    arc = np.load(binding.a_mesh_file, allow_pickle=True)
                    if "kx" in arc.files: archive_kx = np.asarray(arc["kx"]).ravel()
                    if "ky" in arc.files: archive_ky = np.asarray(arc["ky"]).ravel()
                    if "eb" in arc.files: archive_eb = np.asarray(arc["eb"]).ravel()
                    del arc
            except Exception:
                pass

            A, _ = load_bound_spectral_arrays(binding)

            def _cmp(name: str, a_axis: np.ndarray, ref_axis: np.ndarray) -> Optional[str]:
                if a_axis.shape != ref_axis.shape:
                    return (
                        f"Bound A {name} axis (shape {a_axis.shape}) does "
                        f"not match the cached M {name} axis (shape "
                        f"{ref_axis.shape})."
                    )
                if not np.allclose(a_axis, ref_axis, atol=ax_tolerance, rtol=0):
                    diff = float(np.max(np.abs(a_axis - ref_axis)))
                    return (
                        f"Bound A {name} axis does not match the cached M "
                        f"{name} axis (max abs diff = {diff:.3e}, "
                        f"tolerance = {ax_tolerance:.1e})."
                    )
                return None

            if ref_kx is not None and A.shape[0] == ref_kx.size:
                a_kx = archive_kx if (archive_kx is not None and archive_kx.size == A.shape[0]) else A[:, 0, 0]
                msg = _cmp("Kx", a_kx, ref_kx)
                if msg is not None:
                    result.a_shape = A.shape
                    result.error_message = msg
                    return result
            if ref_ky is not None and A.shape[1] == ref_ky.size:
                a_ky = archive_ky if (archive_ky is not None and archive_ky.size == A.shape[1]) else A[0, :, 0]
                msg = _cmp("Ky", a_ky, ref_ky)
                if msg is not None:
                    result.a_shape = A.shape
                    result.error_message = msg
                    return result
            if ref_eb is not None and A.shape[2] == ref_eb.size:
                a_eb = archive_eb if (archive_eb is not None and archive_eb.size == A.shape[2]) else A[0, 0, :]
                msg = _cmp("Eb", a_eb, ref_eb)
                if msg is not None:
                    result.a_shape = A.shape
                    result.error_message = msg
                    return result
        except Exception as e:
            result.error_message = (
                f"Could not load A for axis check: {type(e).__name__}: {e}"
            )
            return result
    result.is_compatible = True
    result.a_shape = (binding.cached_nx, binding.cached_ny, binding.cached_neb)
    return result

# ============================================================================
# 16/32  clotho_gui/utils/__init__.py
# ============================================================================

# clotho_gui/utils/__init__.py
from clotho_gui.utils.json_handler import JSONHandler
from clotho_gui.utils.mesh_loader import (
    MeshValidationResult,
    validate_bound_mesh,
    load_bound_mesh_arrays,
    load_mesh_array,
    load_basis_labels,
    commit_validation,
    clear_binding,
    SUPPORTED_FORMATS,
)

__all__ = [
    'JSONHandler',
    'MeshValidationResult',
    'validate_bound_mesh',
    'load_bound_mesh_arrays',
    'load_mesh_array',
    'load_basis_labels',
    'commit_validation',
    'clear_binding',
    'SUPPORTED_FORMATS',
]

# ============================================================================
# 17/32  clotho_gui/module_guis/base_module.py
# ============================================================================

"""
Base class for all module GUIs.
Provides common interface for module lifecycle, config access, and inter-module communication.
"""
from abc import ABC, abstractmethod
from typing import Optional, Dict, Any, List, Tuple

import tkinter as tk


class BaseModuleGUI(ABC):
    """
    Abstract base class for all module GUIs.

    Provides:
    - Module lifecycle (open, close, refresh)
    - SharedConfig integration
    - EventBus communication
    - Inter-module data requests
    """

    def __init__(self, parent: tk.Toplevel, main_gui=None):
        """
        Initialize the module.

        Args:
            parent: The parent Toplevel window for this module
            main_gui: Reference to the main GUI (for cross-module communication)
        """
        self.parent = parent
        self.main_gui = main_gui

        # Get singleton instances
        self.config = self._get_config()
        self.events = self._get_event_bus()

        self.module_name = self.__class__.__name__

        # Track subscriptions for cleanup
        self._config_subscriptions: List[Tuple[str, callable]] = []
        self._event_subscriptions: List[Tuple[Any, callable]] = []

    def _get_config(self):
        """Get the SharedConfig singleton."""
        import sys
        import os
        from shared.config import SharedConfig
        return SharedConfig()

    def _get_event_bus(self):
        """Get the EventBus singleton."""
        import sys
        import os
        from shared.events import EventBus
        return EventBus()

    @abstractmethod
    def create_widgets(self) -> None:
        """Create all module-specific widgets. Override in subclass."""
        pass

    @abstractmethod
    def on_open(self) -> None:
        """Called when module is opened. Override for initialization."""
        pass

    @abstractmethod
    def on_close(self) -> None:
        """Called when module is closed. Override for cleanup."""
        pass

    def refresh(self) -> None:
        """Refresh module display with current config values."""
        pass

    # --- Config Integration ---
    def get_config(self, key: str, default: Any = None) -> Any:
        """Get a value from SharedConfig."""
        return self.config.get(key, default)

    def set_config(self, key: str, value: Any, notify: bool = True) -> None:
        """Set a value in SharedConfig."""
        self.config.set(key, value, notify)

    def update_config(self, data: Dict[str, Any], notify: bool = True) -> None:
        """Bulk update SharedConfig."""
        self.config.update(data, notify)

    def subscribe_config(self, key: str, callback: callable) -> None:
        """Subscribe to a config key change."""
        self.config.subscribe(key, callback)
        self._config_subscriptions.append((key, callback))

    # --- Event System Integration ---
    def subscribe_event(self, event_type, handler: callable) -> None:
        """Subscribe to an event type."""
        import sys, os
        from shared.events import EventType
        if isinstance(event_type, EventType):
            self.events.subscribe(event_type, handler)
            self._event_subscriptions.append((event_type, handler))

    def publish_event(self, event_type, data: Dict[str, Any] = None) -> None:
        """Publish an event to the EventBus."""
        import sys, os
        from shared.events import Event
        event = Event(event_type, self.module_name, data or {})
        self.events.publish(event)

    # --- Cross-Module Communication ---
    def request_data_from(self, target_module: str, data_key: str) -> Any:
        """Request data from another module via SharedConfig."""
        return self.config.request_data(target_module, data_key)

    def send_data_to(self, target_module: str, data_key: str, data: Any) -> None:
        """Send data to another module via SharedConfig."""
        self.config.send_data(target_module, data_key, data)

    def cleanup(self) -> None:
        """Unsubscribe from all events and config changes. Call in on_close."""
        # Unsubscribe from config
        for key, callback in self._config_subscriptions:
            self.config.unsubscribe(key, callback)
        self._config_subscriptions.clear()

        # Unsubscribe from events
        for event_type, handler in self._event_subscriptions:
            self.events.unsubscribe(event_type, handler)
        self._event_subscriptions.clear()

        # Unregister module
        self.config.unregister_module(self.module_name)

# ============================================================================
# 18/32  clotho_gui/module_guis/spectral.py
# ============================================================================

"""
Spectral function A(k, Eb) parameterizations for Phase 2 multi-pol fitting.

Provides pluggable forms (constant, Lorentz, quadratic bare band, full
Fermi liquid) for the single-electron spectral function. Each form
exposes a uniform interface so the multi-pol fitter can chain through
analytical gradients.

Interface
---------
Each form is a subclass of :class:`SpectralForm` and implements:

- ``value(params, kx, ky, eb)`` -- returns ``A(k, Eb)`` array (same shape
  as ``kx``).
- ``gradient(params, kx, ky, eb)`` -- returns ``d A / d params`` with
  shape ``(n_params,) + kx.shape`` (one gradient field per parameter).
- ``initial_guess(kx, ky, eb, intensity_per_pol)`` -- returns a
  length-``n_params`` initial estimate from the experimental intensities.
- ``param_names`` -- list of human-readable parameter names (length
  ``n_params``).
- ``n_params`` -- convenience property (len of ``param_names``).

Registry
--------
:data:`SPECTRAL_FORMS` is a dict mapping form name to instance. Use
:func:`get_spectral_form` to look up by name (raises ``ValueError``
on unknown name).
"""

from abc import ABC, abstractmethod
from typing import Sequence, Optional

import numpy as np


def _softmax(x: np.ndarray, axis: int = -1) -> np.ndarray:
    """Numerically stable softmax.

    Same helper used in :mod:`clotho_gui.module_guis.fitting`; mirrored
    here so the spectral forms can be tested in isolation. Supports
    complex inputs (used by complex-step gradient verification) — the
    shift is taken from the real part so the exp magnitudes stay in a
    sensible range regardless of the imaginary component.
    """
    x = np.asarray(x)
    if np.iscomplexobj(x):
        # Complex-safe: subtract the max of Re(x) to bound |exp|
        shift = np.max(x.real, axis=axis, keepdims=True)
    else:
        shift = np.max(x, axis=axis, keepdims=True)
    e = np.exp(x - shift)
    return e / np.sum(e, axis=axis, keepdims=True)


class SpectralForm(ABC):
    """Base class for A(k, Eb) parameterizations.

    Subclasses must set :attr:`param_names` and implement
    :meth:`value` and :meth:`gradient`. The :meth:`initial_guess`
    method has a default (zeros) but should be overridden for the
    forms whose parameters have a non-trivial meaning.
    """

    name: str = "abstract"
    param_names: Sequence[str] = ()

    @property
    def n_params(self) -> int:
        return len(self.param_names)

    @abstractmethod
    def value(
        self, params: np.ndarray,
        kx: np.ndarray, ky: np.ndarray, eb: np.ndarray,
    ) -> np.ndarray:
        """Compute ``A(k, Eb)`` at the given (kx, ky, eb) grid."""
        raise NotImplementedError

    @abstractmethod
    def gradient(
        self, params: np.ndarray,
        kx: np.ndarray, ky: np.ndarray, eb: np.ndarray,
    ) -> np.ndarray:
        """Analytical gradient ``d A / d params``.

        Returns:
            Array of shape ``(n_params,) + kx.shape``. ``g[p]`` is the
            gradient of ``A`` with respect to ``params[p]`` at every
            (kx, ky, eb) point.
        """
        raise NotImplementedError

    def initial_guess(
        self, kx: np.ndarray, ky: np.ndarray, eb: np.ndarray,
        intensity_per_pol: Sequence[np.ndarray],
    ) -> np.ndarray:
        """Estimate parameters from experimental intensities.

        Args:
            kx, ky, eb: the (Kx, Ky, Eb) mesh arrays (must share shape).
            intensity_per_pol: list of M arrays (one per polarization),
                each of shape ``kx.shape``. May be empty (e.g. for
                pure forward evaluation); the default implementation
                then returns zeros.

        Returns:
            1-D array of length ``n_params``.
        """
        return np.zeros(self.n_params, dtype=float)

    def __repr__(self) -> str:
        return f"<{type(self).__name__} name={self.name!r} n_params={self.n_params}>"


# ---------------------------------------------------------------------------
# Concrete forms
# ---------------------------------------------------------------------------
class ConstantForm(SpectralForm):
    """``A(k, Eb) = A_const``.

    Simplest form. Single free parameter, no (k, Eb) dependence. Useful
    as a Phase-1-style baseline when extended to multi-pol fitting, and
    as a sanity check that the gradient plumbing works.
    """

    name = "constant"
    param_names = ("A_const",)

    def value(self, params, kx, ky, eb):
        A_const = params[0]
        return np.full_like(kx, A_const, dtype=float)

    def gradient(self, params, kx, ky, eb):
        return np.array([np.ones_like(kx, dtype=float)])

    def initial_guess(self, kx, ky, eb, intensity_per_pol):
        if not intensity_per_pol:
            return np.array([1.0])
        all_I = np.concatenate(
            [np.asarray(i, dtype=float).ravel() for i in intensity_per_pol]
        )
        # A_const² scales the squared |M|, so a robust initial guess
        # is sqrt(<I>) -- the fitter will adjust the scale to balance
        # <I> with the actual matrix-element magnitudes.
        return np.array([np.sqrt(max(np.mean(all_I), 1e-12))])


class LorentzForm(SpectralForm):
    """``A(k, Eb) = 1 / [(Eb - ε₀(k))² + Γ²]`` with linear bare band.

    ``ε₀(k) = c_kx · kx + c_ky · ky + c_0``  (linear in K)
    Free parameters (4):
        ``[c_kx, c_ky, c_0, Gamma]``
    """

    name = "lorentz"
    param_names = ("c_kx", "c_ky", "c_0", "Gamma")

    def value(self, params, kx, ky, eb):
        c_kx, c_ky, c_0, Gamma = params
        eps_0 = c_kx * kx + c_ky * ky + c_0
        denom = (eb - eps_0) ** 2 + Gamma ** 2
        return 1.0 / denom

    def gradient(self, params, kx, ky, eb):
        c_kx, c_ky, c_0, Gamma = params
        eps_0 = c_kx * kx + c_ky * ky + c_0
        denom = (eb - eps_0) ** 2 + Gamma ** 2
        A = 1.0 / denom
        A2 = A * A
        two_diff = 2.0 * (eb - eps_0)
        return np.array([
            A2 * two_diff * kx,        # dA/dc_kx  = 2(eb-eps)kx / denom^2
            A2 * two_diff * ky,        # dA/dc_ky
            A2 * two_diff,             # dA/dc_0
            -A2 * 2.0 * Gamma,         # dA/dGamma = -2Γ / denom^2
        ])

    def initial_guess(self, kx, ky, eb, intensity_per_pol):
        if not intensity_per_pol:
            return np.zeros(self.n_params)
        I_mean = np.mean(
            np.stack([np.asarray(i, dtype=float) for i in intensity_per_pol]),
            axis=0,
        )
        I_flat = I_mean.ravel()
        if I_flat.size == 0 or I_flat.max() <= 0:
            return np.zeros(self.n_params)
        peak_idx = int(np.argmax(I_flat))
        c_0 = float(eb.ravel()[peak_idx])
        # Γ from the variance of (Eb - peak_Eb) weighted by intensity.
        # This is a rough FWHM proxy; the fitter refines it.
        var = float(np.average((eb.ravel() - c_0) ** 2,
                               weights=I_flat + 1e-12))
        Gamma = float(np.sqrt(max(var, 1e-6)))
        return np.array([0.0, 0.0, c_0, Gamma])


class QuadraticBareBandForm(SpectralForm):
    """``A(k, Eb) = 1 / [(Eb - ε₀(k))² + Γ²]`` with quadratic bare band.

    ``ε₀(k) = a1·kx² + a2·ky² + a3·kx·ky + b1·kx + b2·ky + c_0``
    Free parameters (7): ``[a1, a2, a3, b1, b2, c_0, Gamma]``

    This is the canonical "parabolic band + constant broadening"
    form, used in many ARPES analyses of nearly-free-electron bands.
    """

    name = "quadratic_bare"
    param_names = (
        "a_kx2", "a_ky2", "a_kxky",
        "b_kx", "b_ky", "c_0", "Gamma",
    )

    def value(self, params, kx, ky, eb):
        a1, a2, a3, b1, b2, c0, Gamma = params
        eps_0 = (a1 * kx * kx + a2 * ky * ky + a3 * kx * ky
                 + b1 * kx + b2 * ky + c0)
        denom = (eb - eps_0) ** 2 + Gamma ** 2
        return 1.0 / denom

    def gradient(self, params, kx, ky, eb):
        a1, a2, a3, b1, b2, c0, Gamma = params
        eps_0 = (a1 * kx * kx + a2 * ky * ky + a3 * kx * ky
                 + b1 * kx + b2 * ky + c0)
        denom = (eb - eps_0) ** 2 + Gamma ** 2
        A = 1.0 / denom
        A2 = A * A
        two_diff = 2.0 * (eb - eps_0)
        return np.array([
            A2 * two_diff * kx * kx,         # dA/da1
            A2 * two_diff * ky * ky,         # dA/da2
            A2 * two_diff * kx * ky,         # dA/da3
            A2 * two_diff * kx,              # dA/db1
            A2 * two_diff * ky,              # dA/db2
            A2 * two_diff,                   # dA/dc0
            -A2 * 2.0 * Gamma,               # dA/dGamma = -2Γ / denom^2
        ])

    def initial_guess(self, kx, ky, eb, intensity_per_pol):
        if not intensity_per_pol:
            return np.zeros(self.n_params)
        I_mean = np.mean(
            np.stack([np.asarray(i, dtype=float) for i in intensity_per_pol]),
            axis=0,
        )
        I_flat = I_mean.ravel()
        if I_flat.size == 0 or I_flat.max() <= 0:
            return np.zeros(self.n_params)
        peak_idx = int(np.argmax(I_flat))
        c_0 = float(eb.ravel()[peak_idx])
        var = float(np.average((eb.ravel() - c_0) ** 2,
                               weights=I_flat + 1e-12))
        Gamma = float(np.sqrt(max(var, 1e-6)))
        return np.array([0.0, 0.0, 0.0, 0.0, 0.0, c_0, Gamma])


class FermiLiquidForm(SpectralForm):
    """``A(k, Eb) = 1 / [(Eb - ε₀(k) - Re Σ)² + (Im Σ)²]``.

    Quadratic bare band + linear real self-energy + quadratic imaginary
    self-energy:

        ``ε₀(k) = a1·kx² + a2·ky² + a3·kx·ky + b1·kx + b2·ky + c_0``
        ``Re Σ = λ · Eb``            (linear in Eb; "mass enhancement")
        ``Im Σ = Γ₀ + β · Eb²``      (energy-dependent broadening)

    Free parameters (9): ``[a1, a2, a3, b1, b2, c_0, lambda_re, Gamma_0, beta]``

    The most physically complete form supported in Phase 2. Reduces
    to :class:`QuadraticBareBandForm` when ``lambda_re = beta = 0`` and
    ``Γ = Γ₀`` is constant.
    """

    name = "fermi_liquid"
    param_names = (
        "a_kx2", "a_ky2", "a_kxky",
        "b_kx", "b_ky", "c_0",
        "lambda_re", "Gamma_0", "beta",
    )

    def value(self, params, kx, ky, eb):
        a1, a2, a3, b1, b2, c0, lam, G0, beta = params
        eps_0 = (a1 * kx * kx + a2 * ky * ky + a3 * kx * ky
                 + b1 * kx + b2 * ky + c0)
        re_sigma = lam * eb
        im_sigma = G0 + beta * eb * eb
        delta = eb - eps_0 - re_sigma
        denom = delta * delta + im_sigma * im_sigma
        return 1.0 / denom

    def gradient(self, params, kx, ky, eb):
        a1, a2, a3, b1, b2, c0, lam, G0, beta = params
        eps_0 = (a1 * kx * kx + a2 * ky * ky + a3 * kx * ky
                 + b1 * kx + b2 * ky + c0)
        re_sigma = lam * eb
        im_sigma = G0 + beta * eb * eb
        delta = eb - eps_0 - re_sigma
        denom = delta * delta + im_sigma * im_sigma
        A = 1.0 / denom
        A2 = A * A
        two_delta = 2.0 * delta
        two_im = 2.0 * im_sigma
        return np.array([
            A2 * two_delta * kx * kx,         # dA/da1  (delta deps on -eps_0)
            A2 * two_delta * ky * ky,         # dA/da2
            A2 * two_delta * kx * ky,         # dA/da3
            A2 * two_delta * kx,              # dA/db1
            A2 * two_delta * ky,              # dA/db2
            A2 * two_delta,                   # dA/dc0
            A2 * two_delta * eb,              # dA/dlambda  (delta deps on -re_sigma = -lam*Eb)
            -A2 * two_im,                     # dA/dGamma_0 = -2(ImΣ) / denom^2
            -A2 * two_im * eb * eb,           # dA/dbeta   = -2(ImΣ)·Eb² / denom^2
        ])

    def initial_guess(self, kx, ky, eb, intensity_per_pol):
        if not intensity_per_pol:
            return np.zeros(self.n_params)
        I_mean = np.mean(
            np.stack([np.asarray(i, dtype=float) for i in intensity_per_pol]),
            axis=0,
        )
        I_flat = I_mean.ravel()
        if I_flat.size == 0 or I_flat.max() <= 0:
            return np.zeros(self.n_params)
        peak_idx = int(np.argmax(I_flat))
        c_0 = float(eb.ravel()[peak_idx])
        var = float(np.average((eb.ravel() - c_0) ** 2,
                               weights=I_flat + 1e-12))
        G0 = float(np.sqrt(max(var, 1e-6)))
        return np.array([0.0, 0.0, 0.0, 0.0, 0.0, c_0, 0.0, G0, 0.0])


# ---------------------------------------------------------------------------
# Phase 3 — Advanced forms
# ---------------------------------------------------------------------------
class MultiPeakForm(SpectralForm):
    """Superposition of ``n_peaks`` Lorentz peaks with shared structure.

    ``A(k, Eb) = Σⱼ wⱼ · Lⱼ(k, Eb)``

    where ``Lⱼ(k, Eb) = 1 / [(Eb - εⱼ(k))² + Γⱼ²]`` with linear bare band

        ``εⱼ(k) = c_kx_j · kx + c_ky_j · ky + c_0_j``

    and ``wⱼ = softmax(α)[j]`` (internally normalized weights).

    Free parameters (5 per peak, total ``5·n_peaks``):

        Peak 0: ``[c_kx_0, c_ky_0, c_0_0, Gamma_0, alpha_0]``
        Peak 1: ``[c_kx_1, c_ky_1, c_0_1, Gamma_1, alpha_1]``
        ...

    Reduces to a (single-peak) Lorentzian when ``n_peaks = 1`` (the
    weight logit becomes redundant; softmax gives ``w_0 = 1``).

    Use this form when the experimental data shows two or more bands
    contributing to the spectral weight at the same ``(k, Eb)`` — e.g.
    spin-orbit split bands, surface and bulk resonances, or hybridised
    multi-orbital manifolds.
    """

    name = "multi_peak"
    _PEAK_PARAM_NAMES = ("c_kx", "c_ky", "c_0", "Gamma", "alpha")
    _N_PER_PEAK = 5

    def __init__(self, n_peaks: int = 2):
        if n_peaks < 1:
            raise ValueError(f"n_peaks must be >= 1, got {n_peaks}")
        self.n_peaks = int(n_peaks)
        # Build per-peak param names like p0_c_kx, p1_Gamma, etc.
        names = []
        for j in range(self.n_peaks):
            for p in self._PEAK_PARAM_NAMES:
                names.append(f"p{j}_{p}")
        # Override class attribute by instance attribute (the form's
        # value()/gradient() read self.param_names).
        self.param_names = tuple(names)

    @property
    def n_params(self) -> int:
        return self._N_PER_PEAK * self.n_peaks

    def value(self, params, kx, ky, eb):
        # weights via softmax over alpha
        alphas = np.array([params[j * self._N_PER_PEAK + 4]
                           for j in range(self.n_peaks)])
        w = _softmax(alphas)  # (J,)
        A = np.zeros_like(kx, dtype=float)
        for j in range(self.n_peaks):
            c_kx, c_ky, c0, G, _ = params[j * self._N_PER_PEAK:
                                          (j + 1) * self._N_PER_PEAK]
            eps_j = c_kx * kx + c_ky * ky + c0
            denom = (eb - eps_j) ** 2 + G * G
            A = A + w[j] / denom
        return A

    def gradient(self, params, kx, ky, eb):
        # Pre-compute per-peak denom and A_j
        alphas = np.array([params[j * self._N_PER_PEAK + 4]
                           for j in range(self.n_peaks)])
        w = _softmax(alphas)  # (J,)
        eps_j = np.empty((self.n_peaks,) + kx.shape)
        denom_j = np.empty((self.n_peaks,) + kx.shape)
        A_j = np.empty((self.n_peaks,) + kx.shape)
        for j in range(self.n_peaks):
            c_kx, c_ky, c0, G, _ = params[j * self._N_PER_PEAK:
                                          (j + 1) * self._N_PER_PEAK]
            eps_j[j] = c_kx * kx + c_ky * ky + c0
            denom_j[j] = (eb - eps_j[j]) ** 2 + G * G
            A_j[j] = 1.0 / denom_j[j]

        # Total A
        A = np.tensordot(w, A_j, axes=1)  # (kx.shape,)

        # Build the (n_params,)+kx.shape gradient
        grad = np.empty((self.n_params,) + kx.shape, dtype=float)
        for j in range(self.n_peaks):
            base = j * self._N_PER_PEAK
            c_kx, c_ky, c0, G, _ = params[base:base + 5]
            two_diff = 2.0 * (eb - eps_j[j])
            # dA/dc_kx = w_j · 2(eb-eps_j)·kx / denom_j² = w_j · A_j² · two_diff·kx
            grad[base + 0] = w[j] * A_j[j] ** 2 * two_diff * kx
            grad[base + 1] = w[j] * A_j[j] ** 2 * two_diff * ky
            grad[base + 2] = w[j] * A_j[j] ** 2 * two_diff
            grad[base + 3] = -w[j] * A_j[j] ** 2 * 2.0 * G
            # dA/dalpha_j = Σ_l (∂w_l/∂alpha_j)·A_l
            #              = Σ_l w_l (δ_{lj} - w_j) A_l
            #              = w_j (A_j - A)
            grad[base + 4] = w[j] * (A_j[j] - A)
        return grad

    def initial_guess(self, kx, ky, eb, intensity_per_pol):
        if not intensity_per_pol:
            return np.zeros(self.n_params)
        I_mean = np.mean(
            np.stack([np.asarray(i, dtype=float) for i in intensity_per_pol]),
            axis=0,
        )
        I_flat = I_mean.ravel()
        if I_flat.size == 0 or I_flat.max() <= 0:
            return np.zeros(self.n_params)
        # All peaks start at the same Eb_peak, with alphas=0 → equal weights.
        peak_idx = int(np.argmax(I_flat))
        c_0 = float(eb.ravel()[peak_idx])
        var = float(np.average((eb.ravel() - c_0) ** 2,
                               weights=I_flat + 1e-12))
        Gamma = float(np.sqrt(max(var, 1e-6)))
        out = np.zeros(self.n_params)
        for j in range(self.n_peaks):
            base = j * self._N_PER_PEAK
            out[base + 0] = 0.0
            out[base + 1] = 0.0
            out[base + 2] = c_0
            out[base + 3] = Gamma
            out[base + 4] = 0.0  # softmax gives 1/n_peaks
        return out


class MDCForm(SpectralForm):
    """Momentum-Distribution-Curve form: Lorentz in K at fixed Eb.

    ``A(kx, ky, Eb) = c0 / [(kx - k0_x)² + (ky - k0_y)² + Γ_k²]``

    Note that this form has **no Eb dependence** — it is appropriate when
    the spectral weight is shaped by momentum rather than energy (e.g.
    nearly-free-electron bands whose MDCs at a fixed binding energy
    are approximately Lorentzian in K).  This is the natural choice for
    extracting a single band crossing from a constant-energy cut.

    Free parameters (4):
        ``[c0, k0_x, k0_y, Gamma_k]``
    """

    name = "mdc"
    param_names = ("c0", "k0_x", "k0_y", "Gamma_k")

    def value(self, params, kx, ky, eb):
        c0, k0_x, k0_y, G = params
        denom = (kx - k0_x) ** 2 + (ky - k0_y) ** 2 + G * G
        return c0 / denom

    def gradient(self, params, kx, ky, eb):
        c0, k0_x, k0_y, G = params
        denom = (kx - k0_x) ** 2 + (ky - k0_y) ** 2 + G * G
        A = c0 / denom
        A_over_c0 = 1.0 / denom       # = A / c0
        two_dx = 2.0 * (kx - k0_x)
        two_dy = 2.0 * (ky - k0_y)
        return np.array([
            A_over_c0,                            # dA/dc0
            c0 * A_over_c0 ** 2 * two_dx,         # dA/dk0_x = c0·2(kx-k0_x)/denom²
            c0 * A_over_c0 ** 2 * two_dy,         # dA/dk0_y
            -c0 * A_over_c0 ** 2 * 2.0 * G,       # dA/dGamma_k
        ])

    def initial_guess(self, kx, ky, eb, intensity_per_pol):
        if not intensity_per_pol:
            return np.zeros(self.n_params)
        I_mean = np.mean(
            np.stack([np.asarray(i, dtype=float) for i in intensity_per_pol]),
            axis=0,
        )
        I_flat = I_mean.ravel()
        if I_flat.size == 0 or I_flat.max() <= 0:
            return np.zeros(self.n_params)
        peak_idx = int(np.argmax(I_flat))
        k0_x0 = float(kx.ravel()[peak_idx])
        k0_y0 = float(ky.ravel()[peak_idx])
        # Width proxy: weighted stddev of K-space distance to peak
        d2 = (kx.ravel() - k0_x0) ** 2 + (ky.ravel() - k0_y0) ** 2
        var = float(np.average(d2, weights=I_flat + 1e-12))
        Gamma = float(np.sqrt(max(var, 1e-6)))
        # c0 initial: A_max = c0 / Gamma²; c0 ≈ A_max · Gamma²
        A_max = float(I_flat.max())
        c0 = A_max * Gamma * Gamma
        return np.array([c0, k0_x0, k0_y0, Gamma])


class FDConvolvedLorentzForm(SpectralForm):
    """Lorentz peak convolved with the Fermi-Dirac thermal-broadening kernel.

    The single-particle spectral function at finite temperature T is

        ``A_fd(k, Eb) = ∫_ω A_lorentz(k, ω) · K_fd(Eb - ω; T) dω``

    where the FD derivative kernel

        ``K_fd(x; T) = (1 / (4T)) · sech²(x / (2T))``

    smears the Lorentzian with a width proportional to T. In the limit
    ``T → 0`` the kernel becomes a Dirac delta, so ``A_fd → A_lorentz``.

    Implementation: discretize the integral on a fixed ``u``-grid where
    ``u = (Eb - ω) / (2T) ∈ [u_min, u_max]``.  With ``u_min = -20``,
    ``u_max = +20``, ``N = 401`` the kernel truncation error is
    ~1e-12 — well below the optimizer's tolerance.

    Free parameters (5): ``[c_kx, c_ky, c_0, Gamma, T]``

    Caveat: a single Lorentz peak with finite T can be very well
    approximated by a wider Lorentz (with ``Γ' = sqrt(Γ² + αT²)``).
    Use this form only if you have a physical reason to keep the
    FD-broadening shape (Fermi-edge asymmetry).
    """

    name = "fd_lorentz"
    param_names = ("c_kx", "c_ky", "c_0", "Gamma", "T")

    # Integration grid: trapezoidal over u in [-20, +20] with N=401.
    # Cached at class load.
    _U_MIN = -20.0
    _U_MAX = 20.0
    _N_U = 401

    def _kernel_grid(self, eb: np.ndarray, T: float):
        """Return ``(omega, du, K)`` for the FD kernel at the given T.

        The kernel itself depends on ``(Eb - omega) / (2T)`` so we cache
        ``u = (Eb - omega) / (2T)`` values to apply to an arbitrary ``eb``
        array at this same T.

        Returns:
            omega: 1-D array of length ``N_U``.
            du:    scalar spacing in u.
            K0:    1-D array of length ``N_U`` — the kernel
                   ``(1/(4T))·sech²(u)`` evaluated at the u-grid.
        """
        u = np.linspace(self._U_MIN, self._U_MAX, self._N_U)
        du = u[1] - u[0]
        # K(omega; T) = (1/(4T))·sech²((Eb - omega)/(2T))
        # At omega = Eb - 2T·u, so K = (1/(4T))·sech²(u) — independent of Eb!
        K0 = (1.0 / (4.0 * T)) / np.cosh(u) ** 2
        # omega for a given eb is eb - 2T·u
        return u, du, K0

    def value(self, params, kx, ky, eb):
        c_kx, c_ky, c0, G, T = params
        if T <= 0:
            # Degenerate: T=0 limit — fall back to plain Lorentz
            eps_0 = c_kx * kx + c_ky * ky + c0
            return 1.0 / ((eb - eps_0) ** 2 + G * G)
        u, du, K0 = self._kernel_grid(eb, T)
        # A_fd(k, eb) = ∫_ω A_lorentz(k, ω) K_fd(eb - ω; T) dω
        #            ≈ Σ_u A_lorentz(k, eb - 2T·u) · K0(u) · (2T·du)
        eps_0 = c_kx * kx + c_ky * ky + c0
        # eb is shape (kx.shape,); u is shape (N_U,).
        # We want omega_grid of shape (N_U,) + kx.shape
        # omega = eb - 2T·u → broadcast: eb[None, ...] - 2T·u[:, None, None, ...]
        u_col = u.reshape((-1,) + (1,) * eb.ndim)
        omega = eb[None, ...] - 2.0 * T * u_col   # (N_U,) + kx.shape
        denom = (omega - eps_0[None, ...]) ** 2 + G * G  # (N_U,) + kx.shape
        integrand = K0.reshape((-1,) + (1,) * eb.ndim) / denom
        return 2.0 * T * du * integrand.sum(axis=0)

    def gradient(self, params, kx, ky, eb):
        c_kx, c_ky, c0, G, T = params
        if T <= 0:
            # T→0 limit: A_fd → A_lorentz, and dA_fd/dT → 0
            # (the spectral function is locally flat in T when there
            # is no thermal broadening to differentiate).  Return the
            # Lorentz 4-vector gradient padded with a zero T-component
            # so the fitter can keep a consistent parameter count.
            lorentz_grad = LorentzForm().gradient(
                np.array([c_kx, c_ky, c0, G]), kx, ky, eb
            )
            zero_T = np.zeros_like(lorentz_grad[0])
            return np.array([lorentz_grad[0], lorentz_grad[1],
                             lorentz_grad[2], lorentz_grad[3], zero_T])
        u, du, K0 = self._kernel_grid(eb, T)
        u_col = u.reshape((-1,) + (1,) * eb.ndim)
        eps_0 = c_kx * kx + c_ky * ky + c0
        omega = eb[None, ...] - 2.0 * T * u_col
        dE = omega - eps_0[None, ...]
        denom = dE * dE + G * G
        A_omega = 1.0 / denom                # (N_U,) + kx.shape
        K_bcast = K0.reshape((-1,) + (1,) * eb.ndim)  # (N_U,) + kx.shape

        # Per-parameter chain rules.
        # Note: c0, c_kx, c_ky, G have the same form as Lorentz gradient,
        #   just convolved with the kernel.
        # dA_fd/d(c_kx) = Σ_u K0(u) · A_omega² · 2 dE · kx · 2T du
        scale = 2.0 * T * du
        A2 = A_omega ** 2
        two_dE = 2.0 * dE
        grad_ckx = scale * (K_bcast * A2 * two_dE * kx[None, ...]).sum(axis=0)
        grad_cky = scale * (K_bcast * A2 * two_dE * ky[None, ...]).sum(axis=0)
        grad_c0 = scale * (K_bcast * A2 * two_dE).sum(axis=0)
        # dA_fd/dGamma = Σ K0 · (-2G)·A_omega² · 2T du
        grad_G = scale * (K_bcast * (-2.0 * G) * A2).sum(axis=0)
        # dA_fd/dT — kernel itself depends on T.
        # A_fd = Σ_u K0(u) · A_omega · 2T du,  with K0 = (1/(4T))·sech²(u).
        # ∂A_fd/∂T = Σ_u [ (∂K0/∂T)·A_omega + K0·(∂A_omega/∂T) ] · 2T du
        #           + K0·A_omega · 2 du    (the 2T du prefactor)
        # ∂A_omega/∂T = -2u, so K0·(∂A_omega/∂T) = -2u·K0·A_omega
        # (and A_omega doesn't depend on T except through omega = eb - 2T·u
        #  → so we have to differentiate denom = (eb - 2T·u - ε)² + Γ² wrt T:
        #  ∂denom/∂T = -2·(eb - 2T·u - ε)·2u = -4u·dE
        #  ∂A_omega/∂T = -1/denom² · ∂denom/∂T = 4u·dE·A_omega²)
        # ∂K0/∂T = -1/(4T²)·sech²(u) = -K0/T
        # contribution 1: prefactor 2T du gives K·A_omega
        prefac_grad = 2.0 * du * (K_bcast * A_omega).sum(axis=0)
        # contribution 2: K derivative → -K0/T
        Kprime_Aomega = -(K_bcast / T) * A_omega
        # contribution 3: A_omega derivative (through omega dependence on T)
        Aprime_Aomega = 4.0 * u_col * dE * A2
        grad_T = (prefac_grad
                  + scale * (Kprime_Aomega + K_bcast * Aprime_Aomega).sum(axis=0))
        return np.array([grad_ckx, grad_cky, grad_c0, grad_G, grad_T])

    def initial_guess(self, kx, ky, eb, intensity_per_pol):
        # Reuse Lorentz initial_guess for the 4 Lorentz params, then pick
        # a small but non-zero T to start with (so the FD kernel is well
        # defined and the fitter can grow / shrink it).
        if not intensity_per_pol:
            return np.zeros(self.n_params)
        lorentz = LorentzForm()
        lorentz_p = lorentz.initial_guess(kx, ky, eb, intensity_per_pol)
        return np.array([lorentz_p[0], lorentz_p[1], lorentz_p[2],
                         lorentz_p[3], 0.01])


# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------
SPECTRAL_FORMS: dict = {
    "constant": ConstantForm(),
    "lorentz": LorentzForm(),
    "quadratic_bare": QuadraticBareBandForm(),
    "fermi_liquid": FermiLiquidForm(),
    # Phase 3 — advanced forms
    "multi_peak_2": MultiPeakForm(n_peaks=2),
    "multi_peak_3": MultiPeakForm(n_peaks=3),
    "mdc": MDCForm(),
    "fd_lorentz": FDConvolvedLorentzForm(),
}


def get_spectral_form(name: str) -> SpectralForm:
    """Look up a spectral form by name.

    Args:
        name: one of the keys of :data:`SPECTRAL_FORMS`
              (``"constant"``, ``"lorentz"``, ``"quadratic_bare"``,
              ``"fermi_liquid"``).

    Returns:
        The shared :class:`SpectralForm` instance for that form.

    Raises:
        ValueError: if ``name`` is not a known form.
    """
    if name not in SPECTRAL_FORMS:
        raise ValueError(
            f"Unknown spectral form {name!r}. "
            f"Choose from {list(SPECTRAL_FORMS.keys())}."
        )
    return SPECTRAL_FORMS[name]


def list_spectral_forms() -> list:
    """Return a list of available spectral form names (sorted)."""
    return sorted(SPECTRAL_FORMS.keys())


def pack_combined_params(
    w_logits: np.ndarray, A_params: np.ndarray
) -> np.ndarray:
    """Concatenate weight logits and spectral params into a single vector.

    Convention: ``x = [w_logits.ravel(), A_params]``. Length is
    ``N_points * n_orb + n_A_params``.
    """
    return np.concatenate([np.asarray(w_logits, dtype=float).ravel(),
                           np.asarray(A_params, dtype=float)])


def unpack_combined_params(
    x: np.ndarray, n_points: int, n_orb: int, n_A_params: int
):
    """Inverse of :func:`pack_combined_params`.

    Returns:
        ``(w_logits (n_points, n_orb), A_params (n_A_params,))``
    """
    x = np.asarray(x, dtype=float)
    n_w = n_points * n_orb
    w_logits = x[:n_w].reshape(n_points, n_orb)
    A_params = x[n_w:n_w + n_A_params]
    return w_logits, A_params

# ============================================================================
# 19/32  clotho_gui/module_guis/intensity.py
# ============================================================================

"""
Forward ARPES intensity I(k, Eb) = A^2(k, Eb) * |M(k, Eb)|^2.

The matrix element M is the computationally heavy term (Gaunt
coefficients, Gegenbauer polynomials, spherical harmonics).  The
spectral function A and the multiplication by A^2 are the cheap
"Step 2" of the forward chain.  This module deliberately contains
no GUI / no Measurement dependency so the forward model can be
unit-tested in isolation and reused by:

  * the Simulation tab (user-driven forward sim)
  * the Fitting tab (synthetic-data generation for tests)
  * downstream notebooks / scripts

Cache layout
------------
The matrix-element map is written to a single ``.npz`` on disk so the
JSON-side Measurement config never carries arrays.  Layout:

    np.savez(
        m_cache_path,
        eb_list=eb_list,            # (n_eb,) float
        m_map_keys=eb_list,         # used as keys, see _encode_map
        # for each Eb: f"m_{i}", f"kx_{i}", f"ky_{i}", f"kz_{i}"
        # arrays of shape (n_perp, n_angle) (single Eb) or 1D
    )

The intensity is written similarly; a separate ``i_cache.npz`` so the
two caches can live independently (re-running Step 2 with a different
A form does not invalidate the M cache).
"""

import os
from typing import Dict, Optional, Sequence, Tuple

import numpy as np

from clotho_gui.module_guis.spectral import SPECTRAL_FORMS, get_spectral_form, list_spectral_forms


# ---------------------------------------------------------------------------
# Pure forward computation (no I/O, no Measurement)
# ---------------------------------------------------------------------------
def compute_intensity_from_M(
    M: np.ndarray,
    Kx: np.ndarray,
    Ky: np.ndarray,
    Eb: np.ndarray,
    A_form_name: str,
    A_params: np.ndarray,
) -> np.ndarray:
    """Compute I(k, Eb) = A^2 * |M|^2 for a single (Kx, Ky, Eb) grid.

    Args:
        M:        complex matrix-element array, shape ``Kx.shape``
                  (typically ``(n_perp, n_angle)`` or 1-D ``(N,)``).
        Kx, Ky:   momentum coordinates matching ``M``.
        Eb:       binding-energy array matching ``M``'s shape.  For a
                  single-Eb run this is a constant array filled with
                  the run's Eb value.
        A_form_name: key of :data:`SPECTRAL_FORMS` (``"lorentz"``,
                  ``"multi_peak_2"``, ...).
        A_params: 1-D array of spectral-form parameters, length
                  ``form.n_params``.

    Returns:
        Real ``I`` array of shape ``M.shape``, dtype float.

    Notes:
        * A is **always** evaluated as a real number — the spectral
          function in ARPES is the single-particle spectral weight,
          not a complex amplitude.
        * A=0 anywhere yields I=0 regardless of M (this is the "no
          quasiparticle weight" limit).
        * No checks are made that ``Kx`` / ``Ky`` / ``Eb`` share
          shape with ``M``; the caller is responsible.  The function
          relies on numpy broadcasting rules.
    """
    form = get_spectral_form(A_form_name)
    A_params = np.asarray(A_params, dtype=float).ravel()
    if A_params.size != form.n_params:
        raise ValueError(
            f"A_form {A_form_name!r} expects {form.n_params} parameters, "
            f"got {A_params.size}"
        )
    A = np.asarray(form.value(A_params, Kx, Ky, Eb), dtype=float)
    return (A * A) * (np.abs(M) ** 2)


def compute_intensity_from_M_map(
    M_map: Dict[float, np.ndarray],
    Kx_map: Dict[float, np.ndarray],
    Ky_map: Dict[float, np.ndarray],
    A_form_name: str,
    A_params: np.ndarray,
    Eb_list: Optional[Sequence[float]] = None,
) -> Dict[float, np.ndarray]:
    """Compute I at every Eb of a pre-computed M map.

    Useful for the "full Eb range" measurement mode where M was
    computed once at many binding energies and the user just wants
    to apply a new A form to all of them.

    Args:
        M_map, Kx_map, Ky_map: per-Eb dicts; keys must be the same.
        A_form_name, A_params: see :func:`compute_intensity_from_M`.
        Eb_list: optional subset / ordering; if None, use
                 ``sorted(M_map.keys())``.

    Returns:
        New ``I_map`` dict with the same keys as ``M_map``.
    """
    if Eb_list is None:
        Eb_list = sorted(M_map.keys())
    out: Dict[float, np.ndarray] = {}
    for Eb in Eb_list:
        Eb = float(Eb)
        if Eb not in M_map:
            raise KeyError(f"Eb={Eb} not present in M_map")
        M = M_map[Eb]
        Kx = Kx_map[Eb]
        Ky = Ky_map[Eb]
        I = compute_intensity_from_M(
            M, Kx, Ky, np.full_like(Kx, Eb, dtype=float),
            A_form_name, A_params,
        )
        out[Eb] = I
    return out


# ---------------------------------------------------------------------------
# M cache (.npz) read / write
# ---------------------------------------------------------------------------
M_CACHE_DIR = "data/M_cache"


def _ensure_cache_dir(cache_dir: str = M_CACHE_DIR) -> str:
    os.makedirs(cache_dir, exist_ok=True)
    return cache_dir


def m_cache_path_for(measurement_id: int, cache_dir: str = M_CACHE_DIR) -> str:
    """Default path for a measurement's M cache."""
    _ensure_cache_dir(cache_dir)
    return os.path.join(cache_dir, f"Measurement_{measurement_id:03d}_M.npz")


def i_cache_path_for(measurement_id: int, a_form_name: str,
                     cache_dir: str = M_CACHE_DIR) -> str:
    """Default path for a measurement's I cache (one per A form)."""
    _ensure_cache_dir(cache_dir)
    safe = a_form_name.replace("/", "_")
    return os.path.join(
        cache_dir, f"Measurement_{measurement_id:03d}_I_{safe}.npz"
    )


def write_m_cache(
    path: str,
    Eb_list: Sequence[float],
    M_map: Dict[float, np.ndarray],
    Kx_map: Dict[float, np.ndarray],
    Ky_map: Dict[float, np.ndarray],
    Kz_map: Optional[Dict[float, np.ndarray]] = None,
    extra: Optional[dict] = None,
) -> str:
    """Persist a full M map to a single .npz.

    Keys written:
        ``eb_list`` (n_eb,)
        ``m_{i}`` / ``kx_{i}`` / ``ky_{i}`` / ``kz_{i}`` per Eb
        any extras supplied via ``extra`` dict

    Returns:
        The path written to.
    """
    Eb_list = np.asarray(list(Eb_list), dtype=float)
    if Kz_map is None:
        Kz_map = {Eb: None for Eb in Eb_list}
    payload: dict = {"eb_list": Eb_list}
    for i, Eb in enumerate(Eb_list):
        Eb = float(Eb)
        payload[f"m_{i}"] = np.asarray(M_map[Eb])
        payload[f"kx_{i}"] = np.asarray(Kx_map[Eb])
        payload[f"ky_{i}"] = np.asarray(Ky_map[Eb])
        kz = Kz_map.get(Eb)
        payload[f"kz_{i}"] = np.asarray(kz) if kz is not None else np.array([])
    if extra:
        for k, v in extra.items():
            payload[k] = np.asarray(v) if not isinstance(v, str) else v
    np.savez(path, **payload)
    return path


def read_m_cache(path: str) -> dict:
    """Load a previously-written M cache.

    Returns a dict with keys:
        ``eb_list``  : ``(n_eb,)`` array
        ``M_map``    : ``{Eb: array}``
        ``Kx_map``   : ``{Eb: array}``
        ``Ky_map``   : ``{Eb: array}``
        ``Kz_map``   : ``{Eb: array or None}``
        ``extra``    : ``dict`` of additional named arrays (may be empty)
    """
    with np.load(path, allow_pickle=False) as data:
        eb_list = data["eb_list"]
        M_map, Kx_map, Ky_map, Kz_map = {}, {}, {}, {}
        for i, Eb in enumerate(eb_list):
            Eb = float(Eb)
            M_map[Eb] = data[f"m_{i}"]
            Kx_map[Eb] = data[f"kx_{i}"]
            Ky_map[Eb] = data[f"ky_{i}"]
            kz = data[f"kz_{i}"]
            Kz_map[Eb] = kz if kz.size else None
        known = {f"m_{i}", f"kx_{i}", f"ky_{i}", f"kz_{i}", "eb_list"}
        extra = {k: data[k] for k in data.files if k not in known}
    return {
        "eb_list": eb_list,
        "M_map": M_map,
        "Kx_map": Kx_map,
        "Ky_map": Ky_map,
        "Kz_map": Kz_map,
        "extra": extra,
    }


def write_i_cache(
    path: str,
    Eb_list: Sequence[float],
    I_map: Dict[float, np.ndarray],
    a_form_name: str,
    a_params: np.ndarray,
    extra: Optional[dict] = None,
) -> str:
    """Persist the forward-simulated intensity."""
    Eb_list = np.asarray(list(Eb_list), dtype=float)
    a_params = np.asarray(a_params, dtype=float)
    payload: dict = {
        "eb_list": Eb_list,
        "a_form_name": a_form_name,
        "a_params": a_params,
    }
    for i, Eb in enumerate(Eb_list):
        Eb = float(Eb)
        payload[f"i_{i}"] = np.asarray(I_map[Eb])
    if extra:
        for k, v in extra.items():
            payload[k] = np.asarray(v) if not isinstance(v, str) else v
    np.savez(path, **payload)
    return path


def read_i_cache(path: str) -> dict:
    """Load a previously-written I cache."""
    with np.load(path, allow_pickle=False) as data:
        eb_list = data["eb_list"]
        I_map = {}
        for i, Eb in enumerate(eb_list):
            I_map[float(Eb)] = data[f"i_{i}"]
        a_form_name = str(data["a_form_name"])
        a_params = data["a_params"]
        known = {f"i_{i}", "eb_list", "a_form_name", "a_params"}
        extra = {k: data[k] for k in data.files if k not in known}
    return {
        "eb_list": eb_list,
        "I_map": I_map,
        "a_form_name": a_form_name,
        "a_params": a_params,
        "extra": extra,
    }


# ---------------------------------------------------------------------------
# Convenience helpers
# ---------------------------------------------------------------------------
def list_available_A_forms() -> list:
    """Public re-export of :func:`spectral.list_spectral_forms`."""
    return list_spectral_forms()


def default_a_params(form_name: str) -> np.ndarray:
    """Return the zero initial-guess for a form (length ``n_params``)."""
    form = get_spectral_form(form_name)
    return np.zeros(form.n_params, dtype=float)


def get_a_form_param_spec(form_name: str) -> Tuple[list, int]:
    """Return ``(param_names, n_params)`` for a given form."""
    form = get_spectral_form(form_name)
    return list(form.param_names), form.n_params

# ============================================================================
# 20/32  clotho_gui/module_guis/self_energy.py
# ============================================================================

"""
Self-energy Sigma(k, Eb) forms for the TB + Sigma -> A pipeline.

The single-particle spectral function in the presence of a self-energy
Sigma = Re Sigma + i * Im Sigma is

    A(k, Eb) = -Im Sigma(k, Eb) / [(Eb - eps_n(k) - Re Sigma)^2 + (Im Sigma)^2]

In the non-interacting limit Sigma -> 0 and A reduces to a delta function
at Eb = eps_n(k).  A non-zero imaginary part is what gives A its finite
width in energy.

Forms implemented (all parameterized by a small set of physically
meaningful parameters; analytical or numerical as appropriate):

  * ``zero``                   — Sigma = 0
  * ``constant_im``            — Sigma = -i * Gamma   (constant broadening)
  * ``lorentz_peak``           — Sigma = Delta - i * Gamma(Eb), energy-dependent Gamma
  * ``fermi_liquid``           — Re Sigma = lambda*Eb;  Im Sigma = Gamma0 + beta*Eb^2
  * ``marginal_fermi_liquid``  — Re Sigma = lambda*Eb*ln|Eb/E_F|;  Im Sigma = Gamma0*max(Eb, 0)

This module follows the same interface conventions as
:mod:`clotho_gui.module_guis.spectral` (which is the equivalent for
A directly, used in the inverse problem).  Sigma forms are typically
*complex*-valued: ``value`` returns a complex ndarray.
"""

from abc import ABC, abstractmethod
from typing import Sequence

import numpy as np


# ---------------------------------------------------------------------------
# Base class
# ---------------------------------------------------------------------------
class SelfEnergyForm(ABC):
    """Base class for Sigma(k, Eb) parameterizations.

    The class interface mirrors :class:`clotho_gui.module_guis.spectral.SpectralForm`
    so the fitter UI can use a single dropdown for both kinds of form.
    """

    name: str = "abstract"
    param_names: Sequence[str] = ()

    @property
    def n_params(self) -> int:
        return len(self.param_names)

    @abstractmethod
    def value(
        self, params: np.ndarray,
        kx: np.ndarray, ky: np.ndarray, eb: np.ndarray,
        eps_k: np.ndarray,
    ) -> np.ndarray:
        """Compute ``Sigma(k, Eb)`` at the given (kx, ky, eb) grid.

        Args:
            params: 1-D array of length ``n_params``.
            kx, ky, eb: 3-D mesh arrays (shape ``(n_kx, n_ky, n_eb)``).
                ``eps_k`` is the bare band energy at each (kx, ky)
                (shape ``(n_kx, n_ky)``); broadcasting handles the
                Eb axis.

        Returns:
            Complex array of the same shape as ``kx`` (and ``eb``).
        """
        raise NotImplementedError

    def initial_guess(
        self, kx: np.ndarray, ky: np.ndarray, eb: np.ndarray,
        eps_k: np.ndarray, intensity: np.ndarray,
    ) -> np.ndarray:
        """Default initial-guess parameters from observed intensity.

        Subclasses with non-trivial structure should override this.
        """
        return np.zeros(self.n_params, dtype=float)

    def __repr__(self) -> str:
        return f"<{type(self).__name__} name={self.name!r} n_params={self.n_params}>"


# ---------------------------------------------------------------------------
# Concrete forms
# ---------------------------------------------------------------------------
class ZeroSelfEnergy(SelfEnergyForm):
    """``Sigma = 0`` (non-interacting limit).

    In this limit A is a delta function at Eb = eps_n(k) — i.e. the
    user is computing the *bare* band structure with no broadening.
    Useful for cross-checking the band eigenvalues before adding
    interaction effects.

    No free parameters.
    """

    name = "zero"
    param_names = ()

    def value(self, params, kx, ky, eb, eps_k):
        return np.zeros_like(kx, dtype=complex)


class ConstantImSelfEnergy(SelfEnergyForm):
    """``Sigma = -i * Gamma`` (constant imaginary broadening).

    This is the simplest non-trivial Sigma and gives A = Gamma / pi /
    [(Eb - eps)^2 + Gamma^2] — a Lorentzian in energy.  Gamma is the
    quasi-particle inverse lifetime, in eV.

    Free parameters (1): ``[Gamma]``
    """

    name = "constant_im"
    param_names = ("Gamma",)

    def value(self, params, kx, ky, eb, eps_k):
        Gamma = float(params[0])
        return np.zeros_like(kx, dtype=complex) - 1j * Gamma

    def initial_guess(self, kx, ky, eb, eps_k, intensity):
        if intensity is None or intensity.size == 0:
            return np.array([0.1])
        # Approximate Gamma from the energy width of the data
        I_flat = np.asarray(intensity, dtype=float).ravel()
        if I_flat.max() <= 0:
            return np.array([0.1])
        peak_idx = int(np.argmax(I_flat))
        c0 = float(eb.ravel()[peak_idx])
        var = float(np.average((eb.ravel() - c0) ** 2, weights=I_flat + 1e-12))
        return np.array([float(np.sqrt(max(var, 1e-6)))])


class LorentzPeakSelfEnergy(SelfEnergyForm):
    """``Sigma = -i * Gamma0 * (1 + alpha * (Eb - eps_k)^2)``.

    A Lorentzian-broadened peak whose width grows quadratically with
    the energy distance from the band — a "soft gap" form.  In the
    limit ``alpha -> 0`` this reduces to :class:`ConstantImSelfEnergy`.

    Free parameters (2): ``[Gamma0, alpha]``
    """

    name = "lorentz_peak"
    param_names = ("Gamma0", "alpha")

    def value(self, params, kx, ky, eb, eps_k):
        Gamma0 = float(params[0])
        alpha = float(params[1])
        # Im Sigma depends on Eb and eps_k
        diff = eb - eps_k[..., None] if eps_k.ndim < eb.ndim else (eb - eps_k)
        gamma = Gamma0 * (1.0 + alpha * diff * diff)
        return -1j * gamma

    def initial_guess(self, kx, ky, eb, eps_k, intensity):
        if intensity is None or intensity.size == 0:
            return np.array([0.1, 0.5])
        I_flat = np.asarray(intensity, dtype=float).ravel()
        if I_flat.max() <= 0:
            return np.array([0.1, 0.5])
        peak_idx = int(np.argmax(I_flat))
        c0 = float(eb.ravel()[peak_idx])
        var = float(np.average((eb.ravel() - c0) ** 2, weights=I_flat + 1e-12))
        Gamma0 = float(np.sqrt(max(var, 1e-6)))
        return np.array([Gamma0, 0.5])


class FermiLiquidSelfEnergy(SelfEnergyForm):
    """``Re Sigma = lambda * Eb``, ``Im Sigma = Gamma0 + beta * Eb^2``.

    The canonical Fermi-liquid self-energy:

      * ``lambda`` is the mass enhancement (Re Sigma slope at EF).
      * ``Gamma0`` is the elastic broadening (impurity, etc.).
      * ``beta`` is the quadratic (Fermi-liquid) inelastic rate.

    When ``lambda = beta = 0`` and ``Gamma0 = Gamma`` this reduces to
    :class:`ConstantImSelfEnergy` with the same Gamma.

    Free parameters (3): ``[lambda, Gamma0, beta]``
    """

    name = "fermi_liquid"
    param_names = ("lambda", "Gamma0", "beta")

    def value(self, params, kx, ky, eb, eps_k):
        lam = float(params[0])
        G0 = float(params[1])
        beta = float(params[2])
        re_sigma = lam * eb
        im_sigma = G0 + beta * eb * eb
        return re_sigma.astype(complex) - 1j * im_sigma.astype(complex)

    def initial_guess(self, kx, ky, eb, eps_k, intensity):
        if intensity is None or intensity.size == 0:
            return np.array([0.0, 0.1, 0.0])
        I_flat = np.asarray(intensity, dtype=float).ravel()
        if I_flat.max() <= 0:
            return np.array([0.0, 0.1, 0.0])
        peak_idx = int(np.argmax(I_flat))
        c0 = float(eb.ravel()[peak_idx])
        var = float(np.average((eb.ravel() - c0) ** 2, weights=I_flat + 1e-12))
        G0 = float(np.sqrt(max(var, 1e-6)))
        return np.array([0.0, G0, 0.0])


class MarginalFermiLiquidSelfEnergy(SelfEnergyForm):
    """``Re Sigma = lambda * Eb * ln|Eb / E_F|``, ``Im Sigma = Gamma0 * max(|Eb|, omega_c)``.

    A phenomenological high-Tc-cuprate form.  ``E_F`` is the Fermi
    energy (treated as a parameter here for flexibility) and
    ``omega_c`` is a low-energy cutoff (also a parameter).

    The logarithmic Re part has a known singularity at Eb=0; we floor
    |Eb| at ``omega_c`` for numerical safety.

    Free parameters (4): ``[lambda, Gamma0, E_F, omega_c]``
    """

    name = "marginal_fermi_liquid"
    param_names = ("lambda", "Gamma0", "E_F", "omega_c")

    def value(self, params, kx, ky, eb, eps_k):
        lam = float(params[0])
        G0 = float(params[1])
        E_F = float(params[2])
        omega_c = float(params[3])
        if omega_c <= 0:
            omega_c = 1e-3
        eb_safe = np.where(np.abs(eb) < omega_c, np.sign(eb) * omega_c, eb)
        re_sigma = lam * eb_safe * np.log(np.abs(eb_safe) / max(E_F, 1e-6))
        im_sigma = G0 * np.maximum(np.abs(eb), omega_c)
        return re_sigma.astype(complex) - 1j * im_sigma.astype(complex)

    def initial_guess(self, kx, ky, eb, eps_k, intensity):
        return np.array([0.5, 0.1, 1.0, 0.05])


# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------
SELF_ENERGY_FORMS: dict = {
    "zero":                  ZeroSelfEnergy(),
    "constant_im":           ConstantImSelfEnergy(),
    "lorentz_peak":          LorentzPeakSelfEnergy(),
    "fermi_liquid":          FermiLiquidSelfEnergy(),
    "marginal_fermi_liquid": MarginalFermiLiquidSelfEnergy(),
}


def get_self_energy_form(name: str) -> SelfEnergyForm:
    """Look up a self-energy form by name (raises ``ValueError`` if unknown)."""
    if name not in SELF_ENERGY_FORMS:
        raise ValueError(
            f"Unknown self-energy form {name!r}. "
            f"Choose from {list(SELF_ENERGY_FORMS.keys())}."
        )
    return SELF_ENERGY_FORMS[name]


def list_self_energy_forms() -> list:
    return sorted(SELF_ENERGY_FORMS.keys())

# ============================================================================
# 21/32  clotho_gui/module_guis/tight_binding.py
# ============================================================================

"""
Tight-Binding (TB) Hamiltonian construction for Clotho.

This module is the "Step 8" forward pipeline: build a TB H(k), extract
the bare band dispersion epsilon_n(k), combine it with a user-chosen
self-energy Sigma(k, Eb), and produce a spectral function A(k, Eb)
that can be fed into the rest of Clotho's forward / inverse stack.

Design intent
-------------
The TB layer is fully decoupled from the self-energy layer:

    Crystal + Orbitals + HoppingParams  --->  H(k)  --->  epsilon_n(k)
                                                              |
                                                              v
                                          SelfEnergyForm.value(Sigma | k, Eb, epsilon)
                                                              |
                                                              v
                                                   A(k, Eb) = tb_spectral.compute_A_from_TB(...)

Slater-Koster two-center integrals are *not* implemented here — we use
a simple distance-based exponential-decay hopping with a hard cutoff,
exactly as requested by the user ("根据两个原子的间距,原子的直径,所属的
电子轨道,自行计算初始hopping参数").  A future PR can replace
``auto_hopping`` with a Slater-Koster implementation without touching
the rest of the pipeline.

All public classes are dataclasses; ``build_hamiltonian`` is the only
function with real work.  Everything is numpy / scipy only.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np


# ---------------------------------------------------------------------------
# Atomic data (diameters, valence orbitals)
# ---------------------------------------------------------------------------
# Empirical atomic diameters in Angstrom.  Values are taken from
# common metallics / covalent radii tables (covalent diameter ~ 2*r_cov
# in most periodic-table data sheets).  Used as the default input to
# the cutoff radius.  Missing entries are filled in at lookup time
# with a generic 1.4 A fallback (carbon-like).
ATOMIC_DIAMETERS_ANGSTROM: Dict[str, float] = {
    "H":  0.74,  "He": 1.40,
    "Li": 3.04,  "Be": 2.28,  "B":  1.70,  "C":  1.54,  "N":  1.46,  "O":  1.42,
    "F":  1.40,  "Ne": 1.54,
    "Na": 3.72,  "Mg": 3.20,  "Al": 2.86,  "Si": 2.34,  "P":  2.20,  "S":  2.08,
    "Cl": 2.00,  "Ar": 1.88,
    "K":  4.64,  "Ca": 3.96,  "Sc": 3.30,  "Ti": 3.20,  "V":  3.06,  "Cr": 2.80,
    "Mn": 2.80,  "Fe": 2.68,  "Co": 2.66,  "Ni": 2.62,  "Cu": 2.56,  "Zn": 2.78,
    "Ga": 2.68,  "Ge": 2.44,  "As": 2.40,  "Se": 2.40,  "Br": 2.34,
    "Rb": 5.04,  "Sr": 4.30,  "Y":  3.96,  "Zr": 3.58,  "Nb": 3.32,  "Mo": 3.10,
    "Tc": 2.96,  "Ru": 2.78,  "Rh": 2.76,  "Pd": 2.80,  "Ag": 2.88,  "Cd": 3.00,
    "In": 3.00,  "Sn": 2.84,  "Sb": 2.80,  "Te": 2.76,  "I":  2.66,
    "Cs": 5.44,  "Ba": 4.60,  "La": 3.96,  "Hf": 3.40,  "Ta": 3.20,  "W":  3.00,
    "Re": 2.86,  "Os": 2.72,  "Ir": 2.74,  "Pt": 2.78,  "Au": 2.86,  "Hg": 3.00,
    "Tl": 3.20,  "Pb": 3.00,  "Bi": 3.00,
}

# Default valence-orbital set per element.  Used when the user does not
# pass ``orbitals`` explicitly.  Only the most common choices for the
# valence shell of each row are listed — s and p for the main group,
# d added for transition metals.
DEFAULT_VALENCE_ORBITALS: Dict[str, List[str]] = {
    "H":  ["s"],
    "Li": ["s"], "Be": ["s"], "B": ["s", "py", "pz", "px"], "C": ["s", "py", "pz", "px"],
    "N":  ["s", "py", "pz", "px"], "O": ["s", "py", "pz", "px"],
    "F":  ["s", "py", "pz", "px"], "Ne": ["s", "py", "pz", "px"],
    "Na": ["s"], "Mg": ["s"], "Al": ["s", "py", "pz", "px"], "Si": ["s", "py", "pz", "px"],
    "P":  ["s", "py", "pz", "px"], "S": ["s", "py", "pz", "px"],
    "Cl": ["s", "py", "pz", "px"], "Ar": ["s", "py", "pz", "px"],
    "K":  ["s"], "Ca": ["s"], "Sc": ["s", "dxy", "dyz", "dz2", "dxz", "dx2y2"],
    "Ti": ["s", "dxy", "dyz", "dz2", "dxz", "dx2y2"],
    "V":  ["s", "dxy", "dyz", "dz2", "dxz", "dx2y2"],
    "Cr": ["s", "dxy", "dyz", "dz2", "dxz", "dx2y2"],
    "Mn": ["s", "dxy", "dyz", "dz2", "dxz", "dx2y2"],
    "Fe": ["s", "dxy", "dyz", "dz2", "dxz", "dx2y2"],
    "Co": ["s", "dxy", "dyz", "dz2", "dxz", "dx2y2"],
    "Ni": ["s", "dxy", "dyz", "dz2", "dxz", "dx2y2"],
    "Cu": ["s", "dxy", "dyz", "dz2", "dxz", "dx2y2"],
    "Zn": ["s", "dxy", "dyz", "dz2", "dxz", "dx2y2"],
    # 4d / 5d transition metals
    "Pd": ["s", "dxy", "dyz", "dz2", "dxz", "dx2y2"],
    "Pt": ["s", "dxy", "dyz", "dz2", "dxz", "dx2y2"],
    "Au": ["s", "dxy", "dyz", "dz2", "dxz", "dx2y2"],
    "Ag": ["s", "dxy", "dyz", "dz2", "dxz", "dx2y2"],
    # Main group post-transition
    "Ga": ["s", "py", "pz", "px"], "Ge": ["s", "py", "pz", "px"],
    "In": ["s", "py", "pz", "px"], "Sn": ["s", "py", "pz", "px"],
    "Tl": ["s", "py", "pz", "px"], "Pb": ["s", "py", "pz", "px"],
    "Bi": ["s", "py", "pz", "px"],
}

# Default on-site energies (eV) for the valence orbitals.  These are
# very rough reference values — the user is expected to override
# on_site_energies explicitly for any real-material calculation.
DEFAULT_ON_SITE_ENERGIES: Dict[str, float] = {
    "s":    -5.0,
    "py":   -3.0, "pz":   -3.0, "px":   -3.0,
    "dxy":  -2.0, "dyz":  -2.0, "dz2":  -2.0, "dxz":  -2.0, "dx2y2": -2.0,
}

# Default Slater-Koster-like hopping magnitudes (eV) for each orbital
# pair.  These are intentionally *sign-agnostic* — the sign of the
# hopping for a given bond direction comes from the geometry through
# the sign convention used in the calling code (see ``hopping_sign``
# below).  The magnitude is what the user can tune per orbital pair.
DEFAULT_HOPPING_MAGNITUDES: Dict[Tuple[str, str], float] = {
    ("s",   "s"):   1.0,
    ("s",   "py"):  0.8,  ("s",   "pz"):  0.8,  ("s",   "px"):  0.8,
    ("s",   "dxy"): 0.4,  ("s",   "dyz"): 0.4,  ("s",   "dz2"): 0.4,
    ("s",   "dxz"): 0.4,  ("s",   "dx2y2"): 0.4,
    ("py",  "py"):  1.5,  ("pz",  "pz"):  1.5,  ("px",  "px"):  1.5,
    ("py",  "pz"):  0.7,  ("py",  "px"):  0.7,  ("pz",  "px"):  0.7,
    ("py",  "dxy"): 0.6,  ("py",  "dyz"): 0.6,  ("py",  "dz2"): 0.4,
    ("py",  "dxz"): 0.6,  ("py",  "dx2y2"): 0.6,
    ("pz",  "dxy"): 0.6,  ("pz",  "dyz"): 0.6,  ("pz",  "dz2"): 0.4,
    ("pz",  "dxz"): 0.6,  ("pz",  "dx2y2"): 0.6,
    ("px",  "dxy"): 0.6,  ("px",  "dyz"): 0.6,  ("px",  "dz2"): 0.4,
    ("px",  "dxz"): 0.6,  ("px",  "dx2y2"): 0.6,
    ("dxy", "dxy"): 0.8,  ("dyz", "dyz"): 0.8,  ("dz2", "dz2"): 0.8,
    ("dxz", "dxz"): 0.8,  ("dx2y2", "dx2y2"): 0.8,
    ("dxy", "dyz"): 0.4,  ("dxy", "dxz"): 0.4,  ("dxy", "dx2y2"): 0.4,
    ("dyz", "dxz"): 0.4,  ("dyz", "dx2y2"): 0.4, ("dxz", "dx2y2"): 0.4,
}

# Default on-site / nearest-neighbor distance per element (Angstrom).
# Used as a fallback reference distance for the exponential-decay
# hopping when no explicit ``r_ref`` is provided.
DEFAULT_R_REFERENCE_ANGSTROM: Dict[Tuple[str, str], float] = {}


def get_atomic_diameter(element: str) -> float:
    """Look up the empirical atomic diameter (Angstrom)."""
    if element in ATOMIC_DIAMETERS_ANGSTROM:
        return ATOMIC_DIAMETERS_ANGSTROM[element]
    # Sensible fallback for elements not in the table.
    return 1.40


def get_default_orbitals(element: str) -> List[str]:
    """Return the default valence-orbital set for an element."""
    if element in DEFAULT_VALENCE_ORBITALS:
        return list(DEFAULT_VALENCE_ORBITALS[element])
    # Generic s-only fallback for unknown elements.
    return ["s"]


def get_default_hopping_magnitude(orb_a: str, orb_b: str) -> float:
    """Return the default |t0| for an (orb_a, orb_b) pair."""
    key = (orb_a, orb_b)
    if key in DEFAULT_HOPPING_MAGNITUDES:
        return DEFAULT_HOPPING_MAGNITUDES[key]
    key_rev = (orb_b, orb_a)
    if key_rev in DEFAULT_HOPPING_MAGNITUDES:
        return DEFAULT_HOPPING_MAGNITUDES[key_rev]
    return 0.5  # generic fallback


# ---------------------------------------------------------------------------
# Crystal data classes
# ---------------------------------------------------------------------------
@dataclass
class Atom:
    """A single atom in the unit cell.

    Attributes:
        element:  chemical symbol (case-insensitive, normalized to title-case).
        position: 3-vector of Cartesian coordinates inside the unit
                  cell (Angstrom).  For a periodic system the full
                  set of atomic positions is the union over all
                  lattice translations of these Cartesian positions.
        orbitals: list of valence-orbital names.  If None, the
                  default for the element is used.
    """
    element: str
    position: Tuple[float, float, float]
    orbitals: Optional[List[str]] = None

    def __post_init__(self):
        self.element = self.element.strip().capitalize()
        self.position = tuple(float(x) for x in self.position)
        if self.orbitals is None:
            self.orbitals = get_default_orbitals(self.element)
        else:
            self.orbitals = list(self.orbitals)

    @property
    def diameter(self) -> float:
        return get_atomic_diameter(self.element)

    def n_orbitals(self) -> int:
        return len(self.orbitals)


@dataclass
class Lattice:
    """Bravais lattice defined by three primitive vectors.

    All entries in Angstrom.  The default is a 1-D chain along x.
    Set ``a2`` to add a 2-D direction, and ``a3`` for a 3-D lattice.
    Setting a vector to ``(0, 0, 0)`` (or very close to it) is
    treated as "this dimension is unused" and the corresponding
    :attr:`n_dim` reduces by one.

    Examples
    --------
        Lattice(a1=(2.0, 0, 0))                       # 1-D chain
        Lattice(a1=(2.0, 0, 0), a2=(0, 2.0, 0))       # 2-D square
        Lattice(a1=(2.0, 0, 0), a2=(1.0, 1.732, 0),
                a3=(0, 0, 3.0))                        # 3-D
    """
    a1: Tuple[float, float, float] = (1.0, 0.0, 0.0)
    a2: Tuple[float, float, float] = (0.0, 0.0, 0.0)
    a3: Tuple[float, float, float] = (0.0, 0.0, 0.0)

    def __post_init__(self):
        self.a1 = np.asarray(self.a1, dtype=float)
        self.a2 = np.asarray(self.a2, dtype=float)
        self.a3 = np.asarray(self.a3, dtype=float)

    @property
    def n_dim(self) -> int:
        """Effective dimensionality: 3, 2, or 1."""
        if np.linalg.norm(self.a3) > 1e-9:
            return 3
        if np.linalg.norm(self.a2) > 1e-9:
            return 2
        return 1

    def reciprocal(self) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Return (b1, b2, b3) — the reciprocal lattice vectors."""
        a1, a2, a3 = self.a1, self.a2, self.a3
        if self.n_dim == 1:
            # 1D: 2*pi / a1 along x
            return np.array([2.0 * np.pi / a1[0], 0.0, 0.0]), np.zeros(3), np.zeros(3)
        if self.n_dim == 2:
            # 2D: use cross(a1, a2) to get normal
            n3 = np.cross(a1, a2)
            n3_norm = np.linalg.norm(n3)
            if n3_norm < 1e-12:
                raise ValueError("a1 and a2 are parallel — cannot define 2D BZ")
            n3 = n3 / n3_norm
            area = np.linalg.norm(np.cross(a1, a2))
            b1 = 2.0 * np.pi * np.cross(n3, a2) / area
            b2 = 2.0 * np.pi * np.cross(a1, n3) / area
            return b1, b2, np.zeros(3)
        # 3D
        volume = np.dot(a1, np.cross(a2, a3))
        if abs(volume) < 1e-12:
            raise ValueError("Degenerate 3D lattice (zero cell volume)")
        b1 = 2.0 * np.pi * np.cross(a2, a3) / volume
        b2 = 2.0 * np.pi * np.cross(a3, a1) / volume
        b3 = 2.0 * np.pi * np.cross(a1, a2) / volume
        return b1, b2, b3


@dataclass
class HoppingParams:
    """Tuning knobs for the distance-based hopping rule.

    The hopping amplitude between two atoms a, b with orbitals alpha, beta
    and bond vector ``R = r_b - r_a + L * (R_1, R_2, R_3)`` (L is the
    lattice-translation index) is

        t = sign(alpha, beta, R) * t0(alpha, beta) * exp(-(|R| - r_ref) / r_decay)

    if ``|R| < cutoff_radius`` (with ``cutoff_radius = cutoff_factor *
    max(diameter_a, diameter_b)``), and 0 otherwise.

    Attributes:
        cutoff_factor: cutoff radius = factor * max(diameter_a, diameter_b).
        decay_length:  exponential decay length in Angstrom.
        t0:             per-orbital-pair magnitude override {orb_a+'+'+orb_b: eV}.
                       Pairs not in the dict use :func:`get_default_hopping_magnitude`.
        r_ref:          reference bond length for the exponential decay
                       {element_a+'+'+element_b: Angstrom}.  Defaults to
                       the sum of atomic diameters if missing.
        on_site_energies: per-orbital on-site energy override
                       {orb_name: eV}.  Falls back to
                       :data:`DEFAULT_ON_SITE_ENERGIES`.
    """
    cutoff_factor: float = 1.5
    decay_length: float = 0.5
    t0: Dict[str, float] = field(default_factory=dict)
    r_ref: Dict[str, float] = field(default_factory=dict)
    on_site_energies: Dict[str, float] = field(default_factory=dict)

    def cutoff_radius(self, atom_a: Atom, atom_b: Atom) -> float:
        return self.cutoff_factor * max(atom_a.diameter, atom_b.diameter)

    def r_reference(self, atom_a: Atom, atom_b: Atom) -> float:
        """Reference bond length for the (a, b) element pair.

        The exponential decay is calibrated so that ``t(r_ref) = t0``
        and the magnitude decays for ``r > r_ref``.  A good r_ref is
        therefore the actual nearest-neighbor distance in the
        crystal, which is auto-detected from the user's atom list on
        first access via :func:`auto_r_reference`.
        """
        key = _element_key(atom_a.element, atom_b.element)
        if key in self.r_ref:
            return self.r_ref[key]
        # Generic fallback: 2.0 A — close to typical NN distances in
        # transition-metal / main-group crystals.  The user should
        # override this for any realistic calculation.
        return 2.0

    def t0_value(self, orb_a: str, orb_b: str) -> float:
        """Magnitude of the (alpha, beta) hopping."""
        key = _orbital_key(orb_a, orb_b)
        if key in self.t0:
            return self.t0[key]
        return get_default_hopping_magnitude(orb_a, orb_b)

    def on_site(self, orb: str) -> float:
        """On-site energy epsilon_alpha for orbital alpha."""
        if orb in self.on_site_energies:
            return self.on_site_energies[orb]
        if orb in DEFAULT_ON_SITE_ENERGIES:
            return DEFAULT_ON_SITE_ENERGIES[orb]
        return -3.0  # generic fallback


def auto_r_reference(atoms: List["Atom"], lattice: "Lattice") -> float:
    """Estimate the natural reference distance for a crystal.

    Returns the smallest non-zero distance between any two atom
    positions in the home unit cell.  Used as a sane default
    r_ref so the exponential-decay hopping at the actual nearest
    neighbor distance is roughly equal to ``t0``.
    """
    if len(atoms) < 2:
        return 2.0
    pos = np.asarray([a.position for a in atoms], dtype=float)
    dmin = float("inf")
    for i in range(len(atoms)):
        for j in range(i + 1, len(atoms)):
            d = float(np.linalg.norm(pos[j] - pos[i]))
            if 1e-6 < d < dmin:
                dmin = d
    if not np.isfinite(dmin):
        return 2.0
    return dmin


def _element_key(el_a: str, el_b: str) -> str:
    return "+".join(sorted([el_a, el_b]))


def _orbital_key(ob_a: str, ob_b: str) -> str:
    return "+".join(sorted([ob_a, ob_b]))


# ---------------------------------------------------------------------------
# TB Crystal: container for atoms + lattice + hopping
# ---------------------------------------------------------------------------
@dataclass
class TBCrystal:
    """A complete tight-binding crystal: atoms + lattice + hopping rule.

    Use :meth:`build_hamiltonian` to get H(k) for a single k, or
    :meth:`band_structure` to evaluate eigenvalues on a (Kx, Ky) grid.
    """
    atoms: List[Atom] = field(default_factory=list)
    lattice: Lattice = field(default_factory=Lattice)
    hopping: HoppingParams = field(default_factory=HoppingParams)

    def n_orbitals(self) -> int:
        return sum(a.n_orbitals() for a in self.atoms)

    def basis_labels(self) -> List[str]:
        """List of human-readable orbital labels: e.g. ``['Cu1.s', 'Cu1.dxy', ...]``"""
        labels: List[str] = []
        for i, a in enumerate(self.atoms, start=1):
            for orb in a.orbitals:
                labels.append(f"{a.element}{i}.{orb}")
        return labels

    def orbital_index(self, atom_idx: int, orbital_name: str) -> int:
        """Global basis index for ``atoms[atom_idx].orbitals[orbital_name]``."""
        idx = 0
        for j, a in enumerate(self.atoms):
            if j == atom_idx:
                return idx + a.orbitals.index(orbital_name)
            idx += a.n_orbitals()
        raise IndexError(f"atom index {atom_idx} out of range")

    # ----------------------------------------------------------------
    # Hopping between two atoms (in a single unit cell, R = 0)
    # ----------------------------------------------------------------
    def hopping_amplitude(
        self, atom_a: Atom, alpha: str, atom_b: Atom, beta: str, R_vec: np.ndarray,
        r_ref_override: Optional[float] = None,
    ) -> complex:
        """Compute t_{alpha, beta}(R) for a specific bond vector.

        Returns a (generally complex) hopping amplitude following the
        distance-based rule.  The phase ``exp(i k . R)`` is **not**
        included here — it is folded into the Bloch sum in
        :meth:`build_hamiltonian`.
        """
        # Use the smaller of the two diameters as the contact scale
        r = float(np.linalg.norm(R_vec))
        if r < 1e-12:
            # On-site: only diagonal H_aa is non-zero.
            return 0.0
        r_cut = self.hopping.cutoff_radius(atom_a, atom_b)
        if r > r_cut:
            return 0.0
        t0 = self.hopping.t0_value(alpha, beta)
        r_ref = (r_ref_override
                 if r_ref_override is not None
                 else self.hopping.r_reference(atom_a, atom_b))
        decay = self.hopping.decay_length
        if decay <= 0:
            raise ValueError("decay_length must be > 0")
        magnitude = t0 * np.exp(-(r - r_ref) / decay)
        return _hopping_sign(alpha, beta, R_vec) * magnitude

    # ----------------------------------------------------------------
    # H(k) and band structure
    # ----------------------------------------------------------------
    def build_hamiltonian(self, k_vec: np.ndarray) -> np.ndarray:
        """Build the Bloch Hamiltonian H(k).

        ``k_vec`` is a length-3 array in inverse Angstrom.  Returns a
        complex Hermitian (n_orb, n_orb) ndarray.
        """
        k_vec = np.asarray(k_vec, dtype=float)
        n = self.n_orbitals()
        H = np.zeros((n, n), dtype=complex)

        # On-site energies (diagonal)
        idx = 0
        for a in self.atoms:
            for orb in a.orbitals:
                H[idx, idx] = self.hopping.on_site(orb)
                idx += 1

        # Off-diagonal: loop over all atom pairs (i, j) and all lattice
        # translations within the cutoff.  In practice for a 1x1x1 cell
        # we just include the R=0 bond plus the R=+/-a_n bonds that fall
        # within the cutoff.  This is the standard "few nearest neighbors"
        # TB approach and is what the user explicitly asked for.
        # For a fully general TB the user would supply a bond list
        # directly; we keep this simple distance-based implementation.
        n_dim = self.lattice.n_dim
        translations = self._bond_translations()

        # Use a sensible default r_ref: the smallest atom-atom
        # distance in the home unit cell.  This calibrates the
        # exponential decay so the nearest-neighbor hopping is
        # roughly equal to t0 and farther neighbors decay.
        r_ref_default = auto_r_reference(self.atoms, self.lattice)

        for i, a_i in enumerate(self.atoms):
            for j, a_j in enumerate(self.atoms):
                # Pre-compute the r_ref for this (i, j) element pair.
                key = _element_key(a_i.element, a_j.element)
                if key in self.hopping.r_ref:
                    r_ref_ij = self.hopping.r_ref[key]
                else:
                    r_ref_ij = r_ref_default
                for t in translations:
                    R = a_j.position - np.asarray(a_i.position) + t
                    r = float(np.linalg.norm(R))
                    # Skip self-bonds to periodic images of the same
                    # atom — those would be the on-site energy of a
                    # *translated* copy and have no place in the
                    # home-cell Bloch Hamiltonian.
                    if i == j and np.linalg.norm(t) > 1e-12:
                        continue
                    r_cut = self.hopping.cutoff_radius(a_i, a_j)
                    if r < 1e-12 or r > r_cut:
                        continue
                    # Build the (i, alpha) <-> (j, beta) block
                    for ii, alpha in enumerate(a_i.orbitals):
                        i_idx = self.orbital_index(i, alpha)
                        for jj, beta in enumerate(a_j.orbitals):
                            j_idx = self.orbital_index(j, beta)
                            t_amp = self.hopping_amplitude(
                                a_i, alpha, a_j, beta, R,
                                r_ref_override=r_ref_ij,
                            )
                            if t_amp == 0.0:
                                continue
                            # Bloch phase exp(i k . R)
                            phase = np.exp(1j * np.dot(k_vec, R))
                            H[i_idx, j_idx] += t_amp * phase
        # Enforce Hermiticity (numerical safety)
        H = 0.5 * (H + H.T.conj())
        return H

    def _bond_translations(self) -> List[np.ndarray]:
        """Enumerate R = n1*a1 + n2*a2 + n3*a3 with |R| < max_cutoff.

        Iterates only over the *non-zero* lattice directions so a
        1-D chain does not get its bonds duplicated by the dummy a2,
        a3 indices.  The cutoff is later re-applied per-pair in
        :meth:`build_hamiltonian`.
        """
        out: List[np.ndarray] = [np.zeros(3)]
        a_vecs = [v for v in (self.lattice.a1, self.lattice.a2, self.lattice.a3)
                  if np.linalg.norm(v) > 1e-9]
        if not a_vecs:
            return out
        max_diam = max((a.diameter for a in self.atoms), default=1.5)
        # Per-axis search range, scaled by the axis length so a
        # 1000-A axis doesn't get searched 1000 cells out.
        ranges = []
        for a in a_vecs:
            n_max = max(1, int(np.ceil(self.hopping.cutoff_factor * max_diam /
                                       max(np.linalg.norm(a), 1e-9))) + 1)
            ranges.append(range(-n_max, n_max + 1))
        for n in ranges[0]:
            for m in ranges[1] if len(ranges) > 1 else (0,):
                for p in ranges[2] if len(ranges) > 2 else (0,):
                    if n == 0 and m == 0 and p == 0:
                        continue
                    R = n * a_vecs[0]
                    if len(a_vecs) > 1:
                        R = R + m * a_vecs[1]
                    if len(a_vecs) > 2:
                        R = R + p * a_vecs[2]
                    out.append(R)
        return out

    # ----------------------------------------------------------------
    # Convenience: eigenvalues on a (Kx, Ky) mesh
    # ----------------------------------------------------------------
    def band_structure(
        self, kx_grid: np.ndarray, ky_grid: np.ndarray,
        kz_grid: Optional[np.ndarray] = None,
    ) -> np.ndarray:
        """Compute all band energies on a regular k-space mesh.

        Returns array of shape ``(n_bands, n_kx, n_ky[, n_kz])`` with
        ``n_bands = n_orbitals``.  Bands are sorted in ascending order
        along the band axis (caller's convention: index 0 = lowest).
        """
        kx_grid = np.asarray(kx_grid, dtype=float)
        ky_grid = np.asarray(ky_grid, dtype=float)
        if kz_grid is None:
            kz_grid = np.array([0.0])
        n = self.n_orbitals()
        # Allocate output as if 3D; squeeze later.
        out = np.empty((n, kx_grid.size, ky_grid.size, kz_grid.size),
                       dtype=float)
        for ix, kx in enumerate(kx_grid):
            for iy, ky in enumerate(ky_grid):
                for iz, kz in enumerate(kz_grid):
                    H = self.build_hamiltonian(np.array([kx, ky, kz]))
                    evals = np.linalg.eigvalsh(H)
                    out[:, ix, iy, iz] = evals
        if kz_grid.size == 1:
            out = out[..., 0]
        return out


# ---------------------------------------------------------------------------
# Sign convention for the orbital-pair hopping
# ---------------------------------------------------------------------------
def _hopping_sign(orb_a: str, orb_b: str, R_vec: np.ndarray) -> float:
    """Sign of the hopping between two orbitals for a given bond.

    Slater-Koster decomposition would give the exact angular factor
    here.  For the distance-based implementation we use a simplified
    convention:

      * s-s, s-d, d-d: sign = +1 (always bonding)
      * s-p, p-p, p-d: sign = +1 if the projection of R on the orbital
        axis is positive, else -1.  This mimics the ``cos(theta)``
        factor of the two-center SK integrals for sigma bonds.
    """
    R = np.asarray(R_vec, dtype=float)
    r = np.linalg.norm(R)
    if r < 1e-12:
        return 1.0
    n_hat = R / r

    s_orbitals = {"s"}
    p_orbitals = {"px", "py", "pz"}
    d_orbitals = {"dxy", "dyz", "dz2", "dxz", "dx2y2"}

    pair = {orb_a, orb_b}
    if pair <= s_orbitals or pair <= d_orbitals or (orb_a in d_orbitals and orb_b in d_orbitals):
        return 1.0
    if orb_a in s_orbitals and orb_b in p_orbitals:
        axis = {"px": np.array([1.0, 0.0, 0.0]),
                "py": np.array([0.0, 1.0, 0.0]),
                "pz": np.array([0.0, 0.0, 1.0])}[orb_b]
        return float(np.sign(np.dot(n_hat, axis)) or 1.0)
    if orb_a in p_orbitals and orb_b in p_orbitals:
        a_axis = {"px": np.array([1.0, 0.0, 0.0]),
                  "py": np.array([0.0, 1.0, 0.0]),
                  "pz": np.array([0.0, 0.0, 1.0])}[orb_a]
        b_axis = {"px": np.array([1.0, 0.0, 0.0]),
                  "py": np.array([0.0, 1.0, 0.0]),
                  "pz": np.array([0.0, 0.0, 1.0])}[orb_b]
        # sigma-bond-like: positive when both projections are aligned
        return float(np.sign(np.dot(n_hat, a_axis) * np.dot(n_hat, b_axis)) or 1.0)
    if (orb_a in p_orbitals and orb_b in d_orbitals) or \
       (orb_a in d_orbitals and orb_b in p_orbitals):
        # Simplified: positive on sigma, sign = sign of cos(theta) with
        # whichever axis the d-orbital has a node along.
        return 1.0
    return 1.0

# ============================================================================
# 22/32  clotho_gui/module_guis/tb_spectral.py
# ============================================================================

"""
Compute the spectral function A(k, Eb) from a TB Hamiltonian and a
self-energy Sigma(k, Eb), and export the result in a Clotho-compatible
format.

Pipeline
--------
    1. The user provides a :class:`TBCrystal` (atoms + lattice + hopping).
    2. A self-energy form is chosen from
       :mod:`clotho_gui.module_guis.self_energy`.
    3. For each (k, Eb):
        a. The TB Hamiltonian H(k) is built and diagonalized to give
           the bare band energies ``eps_n(k)``.
        b. The user picks a band index ``n`` (default 0 = lowest).
        c. ``Sigma(k, Eb)`` is evaluated at that band.
        d. A(k, Eb) is the standard Lehmann representation

                A(k, Eb) = -Im Sigma / [(Eb - eps - Re Sigma)^2 + (Im Sigma)^2]

    4. The 3-D A array is saved together with the (Kx, Ky, Eb) axes
       and a JSON sidecar of TB + Sigma metadata.  The format matches
       the existing :mod:`clotho_gui.module_guis.intensity` I-cache
       layout so the result drops straight into the Fitting tab.

This module is GUI-free and importable from notebooks / scripts.
"""

import json
import os
from dataclasses import asdict
from typing import Optional, Tuple

import numpy as np

from clotho_gui.module_guis.tight_binding import TBCrystal
from clotho_gui.module_guis.self_energy import (
    SELF_ENERGY_FORMS,
    SelfEnergyForm,
    get_self_energy_form,
    list_self_energy_forms,
)


# ---------------------------------------------------------------------------
# Core spectral-function computation
# ---------------------------------------------------------------------------
def compute_A_from_TB(
    crystal: TBCrystal,
    kx_grid: np.ndarray,
    ky_grid: np.ndarray,
    eb_grid: np.ndarray,
    sigma_form_name: str,
    sigma_params: np.ndarray,
    band_index: int = 0,
    kz: float = 0.0,
) -> np.ndarray:
    """Compute A(k, Eb) for one band of a TB crystal + a self-energy.

    Args:
        crystal: the TB model.
        kx_grid, ky_grid: 1-D arrays of k-points in the BZ (inverse
            Angstrom).  The 2-D BZ mesh is the outer product.
        eb_grid: 1-D array of binding energies (eV).  Eb=0 is the
            Fermi level; negative values are occupied.
        sigma_form_name: key of :data:`SELF_ENERGY_FORMS`
            (e.g. ``"constant_im"``, ``"fermi_liquid"``).
        sigma_params: 1-D array of Sigma parameters, length
            ``form.n_params``.
        band_index: which eigenstate of H(k) to use (0 = lowest).
        kz: out-of-plane k for 3-D lattices (ignored for 1-D / 2-D
            crystals).

    Returns:
        Real array of shape ``(n_kx, n_ky, n_eb)`` — the spectral
        function A(k, Eb) in the standard Lorentzian form.
    """
    kx_grid = np.asarray(kx_grid, dtype=float)
    ky_grid = np.asarray(ky_grid, dtype=float)
    eb_grid = np.asarray(eb_grid, dtype=float)
    if kx_grid.ndim != 1 or ky_grid.ndim != 1 or eb_grid.ndim != 1:
        raise ValueError("kx/ky/eb grids must be 1-D")
    if band_index < 0 or band_index >= crystal.n_orbitals():
        raise ValueError(
            f"band_index {band_index} out of range "
            f"(crystal has {crystal.n_orbitals()} bands)"
        )

    sigma_form = get_self_energy_form(sigma_form_name)
    sigma_params = np.asarray(sigma_params, dtype=float).ravel()
    if sigma_params.size != sigma_form.n_params:
        raise ValueError(
            f"sigma_form {sigma_form_name!r} expects {sigma_form.n_params} "
            f"parameters, got {sigma_params.size}"
        )

    n_kx, n_ky, n_eb = kx_grid.size, ky_grid.size, eb_grid.size
    A = np.zeros((n_kx, n_ky, n_eb), dtype=float)

    # 3-D meshgrids for the Sigma call (Sigma expects shape
    # (n_kx, n_ky, n_eb)).
    KX, KY = np.meshgrid(kx_grid, ky_grid, indexing="ij")  # (n_kx, n_ky)
    KX3 = KX[..., None] * np.ones(n_eb)
    KY3 = KY[..., None] * np.ones(n_eb)
    EB3 = np.broadcast_to(eb_grid, (n_kx, n_ky, n_eb)).copy()

    # Bare band on the (k_x, k_y) plane, shape (n_kx, n_ky)
    eps_k = np.empty((n_kx, n_ky), dtype=float)
    for ix, kx in enumerate(kx_grid):
        for iy, ky in enumerate(ky_grid):
            H = crystal.build_hamiltonian(np.array([kx, ky, kz]))
            evals = np.linalg.eigvalsh(H)
            eps_k[ix, iy] = evals[band_index]

    # Evaluate Sigma on the 3-D mesh
    sigma = sigma_form.value(sigma_params, KX3, KY3, EB3, eps_k)
    re_sigma = sigma.real
    im_sigma = sigma.imag

    delta = EB3 - eps_k[..., None] - re_sigma
    denom = delta * delta + im_sigma * im_sigma
    # Im Sigma < 0 by convention — A is positive.
    A = -im_sigma / denom
    # Guard against tiny negative numerical noise around zeros.
    A = np.where(A < 0.0, 0.0, A)
    return A


# ---------------------------------------------------------------------------
# Clotho-compatible export
# ---------------------------------------------------------------------------
A_CACHE_DIR = "data/A_cache"


def _ensure_dir(path: str) -> str:
    os.makedirs(path, exist_ok=True)
    return path


def a_npz_path_for(
    tag: str, sigma_form: str, band_index: int, cache_dir: str = A_CACHE_DIR,
) -> str:
    """Default path for a TB A(k, Eb) export."""
    _ensure_dir(cache_dir)
    safe_sigma = sigma_form.replace("/", "_")
    return os.path.join(
        cache_dir, f"A_{tag}_band{band_index}_{safe_sigma}.npz"
    )


def a_json_path_for(
    tag: str, sigma_form: str, band_index: int, cache_dir: str = A_CACHE_DIR,
) -> str:
    _ensure_dir(cache_dir)
    safe_sigma = sigma_form.replace("/", "_")
    return os.path.join(
        cache_dir, f"A_{tag}_band{band_index}_{safe_sigma}.json"
    )


def write_A(
    path_npz: str,
    kx_grid: np.ndarray,
    ky_grid: np.ndarray,
    eb_grid: np.ndarray,
    A: np.ndarray,
    metadata: dict,
) -> str:
    """Write a Clotho-compatible A(k, Eb) bundle.

    The .npz stores the arrays; the JSON sidecar (written separately
    via :func:`write_A_metadata`) holds the human-readable
    provenance.
    """
    np.savez(
        path_npz,
        kx=np.asarray(kx_grid, dtype=float),
        ky=np.asarray(ky_grid, dtype=float),
        eb=np.asarray(eb_grid, dtype=float),
        A=np.asarray(A, dtype=float),
        # Include the metadata as a pickled dict so single-file
        # consumers don't need to read the sidecar.
        metadata=np.array([_json_dumps(metadata)], dtype=object),
    )
    return path_npz


def write_A_metadata(path_json: str, metadata: dict) -> str:
    """Write the JSON sidecar with crystal + sigma + parameter info."""
    with open(path_json, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2, ensure_ascii=False)
    return path_json


def read_A(path_npz: str) -> dict:
    """Read a Clotho-compatible A(k, Eb) bundle.

    Returns a dict with keys ``kx``, ``ky``, ``eb``, ``A``, and
    ``metadata`` (parsed JSON).
    """
    with np.load(path_npz, allow_pickle=True) as data:
        kx = data["kx"]
        ky = data["ky"]
        eb = data["eb"]
        A = data["A"]
        meta_raw = data["metadata"]
    metadata = _json_loads(str(meta_raw[0])) if meta_raw.size else {}
    return {"kx": kx, "ky": ky, "eb": eb, "A": A, "metadata": metadata}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def list_available_sigma_forms() -> list:
    return list_self_energy_forms()


def build_metadata(
    crystal: TBCrystal,
    sigma_form_name: str,
    sigma_params: np.ndarray,
    band_index: int,
    extra: Optional[dict] = None,
) -> dict:
    """Construct a metadata dict suitable for write_A_metadata."""
    md: dict = {
        "crystal": {
            "atoms": [
                {
                    "element": a.element,
                    "position": list(a.position),
                    "orbitals": list(a.orbitals),
                }
                for a in crystal.atoms
            ],
            "lattice": {
                "a1": list(crystal.lattice.a1),
                "a2": list(crystal.lattice.a2),
                "a3": list(crystal.lattice.a3),
            },
            "n_orbitals": crystal.n_orbitals(),
            "basis_labels": crystal.basis_labels(),
        },
        "hopping": {
            "cutoff_factor": crystal.hopping.cutoff_factor,
            "decay_length": crystal.hopping.decay_length,
            "t0_overrides": dict(crystal.hopping.t0),
            "r_ref_overrides": dict(crystal.hopping.r_ref),
            "on_site_overrides": dict(crystal.hopping.on_site_energies),
        },
        "sigma": {
            "form": sigma_form_name,
            "params": list(np.asarray(sigma_params, dtype=float)),
        },
        "band_index": band_index,
    }
    if extra:
        md["extra"] = dict(extra)
    return md


def _json_dumps(obj) -> str:
    import json
    return json.dumps(obj, ensure_ascii=False, default=_json_default)


def _json_loads(s: str) -> dict:
    import json
    return json.loads(s)


def _json_default(obj):
    """Numpy-array / complex fallback for JSON."""
    if isinstance(obj, (np.ndarray,)):
        return obj.tolist()
    if isinstance(obj, (np.floating,)):
        return float(obj)
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, complex):
        return {"re": obj.real, "im": obj.imag}
    raise TypeError(f"Object of type {type(obj)} is not JSON serializable")

# ============================================================================
# 23/32  clotho_gui/module_guis/fitting.py
# ============================================================================

"""
Orbital vector fitting engine for the inverse problem.

Phase 1 scope (single measurement, A=const):
    Given experimental ARPES intensity I_exp(k, Eb, pol) on a K-space grid,
    recover the per-point orbital weight vectors w_i(k), assuming
    the single-electron spectral function A(k, Eb) is a constant.

Forward model:
    M(k) = PolTerm(k, pol) * sum_i w_i(k) * OrbitalTerm_i(k, n_i, l_i, m_i)
    I_sim(k) = A^2 * |M(k)|^2

Loss:
    L = mean_k [A^2 * |M(k)|^2 - I_exp(k)]^2 + lambda * R_smooth

Free parameter: w_i(k) per (point, orbital) — represented as logits
and softmaxed at forward to enforce sum_i w_i(k) = 1.

Phase 2/3 will add:
    - multi-polarization simultaneous fitting
    - A(k, Eb) as free parameter (analytic forms)
"""

import os
import sys
from abc import ABC, abstractmethod
from typing import List, Tuple, Optional, Sequence, Dict, Any

import numpy as np
from scipy.spatial import KDTree

# Ensure repository root on path so matrixElement/arpes import works

from module_guis.matrixElement import MatrixElement  # noqa: E402


# Default 9-orbital VASP basis (matches Clotho default PBAND order)
DEFAULT_BASIS: List[Tuple[int, int, int]] = [
    (3, 0, 0),   # s
    (3, 1, -1),  # py
    (3, 1, 0),   # pz
    (3, 1, 1),   # px
    (3, 2, -2),  # dxy
    (3, 2, -1),  # dyz
    (3, 2, 0),   # dz2
    (3, 2, 1),   # dxz
    (3, 2, 2),   # dx2-y2
]


def _softmax(x: np.ndarray, axis: int = -1) -> np.ndarray:
    """Numerically stable softmax."""
    x_max = np.max(x, axis=axis, keepdims=True)
    e = np.exp(x - x_max)
    return e / np.sum(e, axis=axis, keepdims=True)


class FittingEngine(ABC):
    """
    Base class for orbital-vector fitting.

    Subclasses implement a specific optimizer (Adam, L-BFGS, LM, SGD)
    by overriding :py:meth:`fit`.

    The forward model, loss, and analytic gradient live here so that
    every optimizer sees an identical objective.
    """

    def __init__(
        self,
        kx: np.ndarray,
        ky: np.ndarray,
        kz: np.ndarray,
        intensity_exp: np.ndarray,
        basis: Sequence[Tuple[int, int, int]],
        *,
        light_polType: str = "P",
        light_azimuth: float = -45.0,
        light_elevation: float = 0.0,
        light_roll: float = 0.0,
        Pol_Chi: float = 45.0,
        Pol_delta: float = 90.0,
        omega: float = 0.0,
        theta: float = 0.0,
        phi: float = 0.0,
        slit: str = "x",
        work_func: float = 4.3,
        slitAcceptedAngle: float = 30.0,
        attenuationLenghth: float = 1.0,
        A_const: float = 1.0,
        lambda_smooth: float = 1e-3,
        n_neighbors: int = 4,
        verbose: bool = True,
    ):
        self.basis = list(basis)
        self.n_orbitals = len(self.basis)
        self.A_const = float(A_const)
        self.lambda_smooth = float(lambda_smooth)
        self.n_neighbors = int(n_neighbors)
        self.verbose = bool(verbose)

        kx = np.asarray(kx, dtype=float).ravel()
        ky = np.asarray(ky, dtype=float).ravel()
        kz = np.asarray(kz, dtype=float).ravel()
        intensity_exp = np.asarray(intensity_exp, dtype=float).ravel()

        assert kx.size == ky.size == kz.size == intensity_exp.size, (
            f"Size mismatch: kx={kx.size}, ky={ky.size}, kz={kz.size}, "
            f"intensity={intensity_exp.size}"
        )
        assert self.n_orbitals >= 1, "basis must be non-empty"

        self.n_points = kx.size
        self.kpoints = np.stack([kx, ky, kz], axis=-1)  # (N, 3)
        self.intensity_exp = intensity_exp

        # ---- Pre-compute PolTerm(k) and OrbitalTerm_i(k) ----
        if self.verbose:
            print(
                f"[FittingEngine] Pre-computing PolTerm and OrbitalTerms "
                f"for {self.n_points} K points, {self.n_orbitals} orbitals..."
            )

        me = MatrixElement(
            hv=21.0,  # unused at this point; reset below
            light_azimuth=light_azimuth,
            light_elevation=light_elevation,
            light_roll=light_roll,
            omega=omega, theta=theta, phi=phi,
            light_polType=light_polType,
            Pol_Chi=Pol_Chi, Pol_delta=Pol_delta,
            slit=slit,
            slitAcceptedAngle=slitAcceptedAngle,
            mcpPixels={"angle": 10, "Ek": 10},
            work_func=work_func,
            attenuationLenghth=attenuationLenghth,
        )
        # Force the K grid
        me.Kx = kx.reshape(1, -1)
        me.Ky = ky.reshape(1, -1)
        me.Kz = kz.reshape(1, -1)
        me.Kxyz = np.stack([kx, ky, kz], axis=0)  # (3, N)
        me.Calc_PolarizationTerm()
        self.pol_term = me.PolTerm.ravel().astype(np.complex128)  # (N,)

        # Orbital term for each basis state
        self.orbital_terms = np.empty(
            (self.n_orbitals, self.n_points), dtype=np.complex128
        )
        for i, (n, l, m) in enumerate(self.basis):
            me.Calc_OrbitalTerm(n, l, m)
            self.orbital_terms[i] = me.OrbitalTerm.ravel().astype(np.complex128)

        # ---- Build neighbor graph for smoothness regularization ----
        # Always build the graph (independent of lambda_smooth) so that
        # lambda_smooth can be tuned post-hoc without rebuilding the engine.
        if self.n_points > self.n_neighbors:
            tree = KDTree(self.kpoints)
            k = min(self.n_neighbors + 1, self.n_points)
            dists, idx = tree.query(self.kpoints, k=k)
            # drop self (column 0)
            self.neighbor_idx = idx[:, 1:].astype(np.intp)  # (N, n_neighbors)
            self.neighbor_dist = dists[:, 1:].astype(float)
        else:
            self.neighbor_idx = None
            self.neighbor_dist = None

        # ---- Caches populated by the forward pass ----
        self._last_w: Optional[np.ndarray] = None        # (N, O) probabilities
        self._last_M: Optional[np.ndarray] = None        # (N,) complex
        self._last_residual: Optional[np.ndarray] = None # (N,) real
        self._last_smooth_grad: Optional[np.ndarray] = None

    # ------------------------------------------------------------------
    # Initial weights
    # ------------------------------------------------------------------
    def initial_weights(self, source: str = "uniform") -> np.ndarray:
        """
        Return initial weight matrix (N, O).

        source:
            - "uniform" : w_i(k) = 1/O for all i, k  (logits = 0)
            - "vasp"    : read from Measurement.external_params.vasp_pband_file
                          (passed in later via vasp_data arg)
            - "efg"     : read from External File Generator bundle
                          (passed in later via efg_data arg)
        """
        if source == "uniform":
            logits = np.zeros((self.n_points, self.n_orbitals), dtype=float)
            return logits
        if source == "vasp":
            raise NotImplementedError(
                "Use initial_weights_from_vasp(pband_file, atom_n) instead."
            )
        if source == "efg":
            raise NotImplementedError(
                "Use initial_weights_from_efg(orbital_vector_file) instead."
            )
        raise ValueError(f"Unknown initial source: {source!r}")

    def initial_weights_from_vasp(
        self, pband_file: str, atom_n: int = 4
    ) -> np.ndarray:
        """
        Build initial logits from a VASP PBAND file.

        Reads Kx,Ky,Kz,E from the PBAND, then constructs w_i(k) as the
        per-row-normalized weights of the 9 PBAND columns.
        """
        data = np.loadtxt(pband_file)
        Kx_p, Ky_p, Kz_p = data[:, 0], data[:, 1], data[:, 2]
        # PBAND columns 5..13 are the 9 orbital weights (in default order).
        # The rows are typically repeated per Eb. We collapse over Eb by
        # taking the row that is closest to each of our kpoints.
        # First, build a (N_pband, 3) array and a KDTree.
        kp_tree_pts = np.stack([Kx_p, Ky_p, Kz_p], axis=-1)
        tree = KDTree(kp_tree_pts)
        _, idx = tree.query(self.kpoints, k=1)

        # PBAND orbital columns in Clotho default order
        orb_cols = data[idx, 5:14]  # (N, 9)
        # Drop negatives / NaN and re-normalize per row.
        orb_cols = np.clip(np.nan_to_num(orb_cols, nan=0.0), 0.0, None)
        row_sum = orb_cols.sum(axis=1, keepdims=True)
        row_sum[row_sum == 0] = 1.0
        w = orb_cols / row_sum  # (N, 9)

        # Pad / truncate to n_orbitals
        w = self._align_orbital_dim(w)
        return self._weights_to_logits(w)

    def initial_weights_from_efg(self, orbital_vector_file: str) -> np.ndarray:
        """
        Build initial logits from an External File Generator bundle file.
        Expects shape (N, O) directly. Order must match self.basis.
        """
        if orbital_vector_file.endswith(".npy"):
            arr = np.load(orbital_vector_file)
        else:
            arr = np.loadtxt(orbital_vector_file)
        arr = np.atleast_2d(arr)
        if arr.shape[0] != self.n_points:
            raise ValueError(
                f"EFG file has {arr.shape[0]} rows, expected {self.n_points}."
            )
        w = self._align_orbital_dim(arr)
        # Normalize
        row_sum = w.sum(axis=1, keepdims=True)
        row_sum[row_sum == 0] = 1.0
        w = w / row_sum
        return self._weights_to_logits(w)

    def initial_weights_from_bound(self, orbital_vec: np.ndarray) -> np.ndarray:
        """
        Build initial logits from an already-loaded bound-mesh orbital vector.

        Accepts the same shapes as the bound mesh validator:
            4D (N, O) flattened along (Nx, Ny, NEb) order — i.e. the
            engine's own canonical flattening
            3D (Nx, Ny, O)    — Eb-independent broadcast across all Eb
            2D (N_total, O)   — already flattened
            1D (O,)          — constant across every point

        The flattening order is C-order over (Nx, Ny, NEb), which matches
        what the engine itself uses internally for the K grid.
        """
        if orbital_vec is None:
            return self.initial_weights("uniform")
        arr = np.asarray(orbital_vec, dtype=float)

        # Flatten to (N_total, O)
        if arr.ndim == 4:
            # (Nx, Ny, NEb, O) — already in engine order
            flat = arr.reshape(self.n_points, arr.shape[-1])
        elif arr.ndim == 3:
            # (Nx, Ny, O) — broadcast over NEb. We need to know NEb; the
            # caller typically passes a mesh that was loaded with the
            # validator, so the last two dims of the kpoints tell us.
            if self.kpoints.shape[0] != self.n_points:
                raise ValueError("Engine kpoints inconsistent with n_points.")
            # The kpoints are flattened C-order over (Nx, Ny, NEb) so
            # NEb is recovered from the unique-Eb count.
            unique_kx = np.unique(self.kpoints[:, 0])
            unique_ky = np.unique(self.kpoints[:, 1])
            unique_eb = np.unique(self.kpoints[:, 2])
            nx, ny, neb = len(unique_kx), len(unique_ky), len(unique_eb)
            if arr.shape[:2] != (nx, ny):
                raise ValueError(
                    f"Orbital-vec shape {arr.shape[:2]} does not match "
                    f"(Nx, Ny) = ({nx}, {ny})."
                )
            # Insert a new axis at position 2 (the Eb slot) and repeat
            # along it NEb times to materialise the full (nx, ny, neb, O)
            # cube; then flatten in C-order to (n_points, O).
            flat = np.repeat(arr[:, :, None, :], neb, axis=2
                             ).reshape(self.n_points, arr.shape[-1])
        elif arr.ndim == 2:
            flat = arr
        elif arr.ndim == 1:
            flat = np.broadcast_to(arr[None, :],
                                   (self.n_points, arr.shape[0])
                                   ).copy()
        else:
            raise ValueError(
                f"Orbital-vec must be 1D-4D, got {arr.ndim}D."
            )

        if flat.shape[0] != self.n_points:
            raise ValueError(
                f"Orbital-vec first dim {flat.shape[0]} does not match "
                f"engine n_points = {self.n_points}."
            )
        w = self._align_orbital_dim(flat)
        row_sum = w.sum(axis=1, keepdims=True)
        row_sum[row_sum == 0] = 1.0
        w = w / row_sum
        return self._weights_to_logits(w)

    def _align_orbital_dim(self, w: np.ndarray) -> np.ndarray:
        """Truncate or zero-pad w to (n_points, n_orbitals)."""
        n_have = w.shape[1]
        if n_have == self.n_orbitals:
            return w
        if n_have > self.n_orbitals:
            return w[:, : self.n_orbitals]
        pad = np.zeros((w.shape[0], self.n_orbitals - n_have), dtype=w.dtype)
        return np.concatenate([w, pad], axis=1)

    @staticmethod
    def _weights_to_logits(w: np.ndarray) -> np.ndarray:
        """Invert softmax on clipped weights (stable)."""
        w = np.clip(w, 1e-12, 1.0)
        w = w / w.sum(axis=-1, keepdims=True)
        return np.log(w)

    # ------------------------------------------------------------------
    # Forward model, loss, and analytic gradient
    # ------------------------------------------------------------------
    def _forward(self, logits: np.ndarray) -> np.ndarray:
        """
        Compute M(k) = PolTerm(k) * sum_i w_i * OrbitalTerm_i(k).

        Args:
            logits: (N, O) free parameter.
        Returns:
            M: (N,) complex
        Side effects: caches self._last_w and self._last_M.
        """
        w = _softmax(logits, axis=-1)  # (N, O)
        # M = PolTerm * (O_term.T @ w.T)  → (N,)
        # orbital_terms is (O, N); w is (N, O)
        orb_contrib = np.einsum("oi,no->n", self.orbital_terms, w)  # (N,)
        M = self.pol_term * orb_contrib
        self._last_w = w
        self._last_M = M
        return M

    def loss(self, logits: np.ndarray) -> float:
        """Scalar loss value."""
        logits = np.asarray(logits).reshape(self.n_points, self.n_orbitals)
        M = self._forward(logits)
        I_sim = (self.A_const ** 2) * (np.abs(M) ** 2)
        residual = I_sim - self.intensity_exp
        self._last_residual = residual
        data_loss = float(np.mean(residual ** 2))
        smooth = self._smoothness(logits) if self.lambda_smooth > 0 else 0.0
        return data_loss + self.lambda_smooth * smooth

    def gradient(self, logits: np.ndarray) -> np.ndarray:
        """
        Analytic gradient dL/dlogits of shape (N, O).

        Chain:
            dL/dM          = 2 * A^2 * (A^2 |M|^2 - I_exp) * M*         (∂/∂M of |M|^2 is M*)
            dL/dw_i        = real( dL/dM * conj(PolTerm * OrbitalTerm_i) )
            dL/dlogits     = Jacobian of softmax @ dL/dw
        """
        logits = np.asarray(logits).reshape(self.n_points, self.n_orbitals)
        M = self._forward(logits)
        I_sim = (self.A_const ** 2) * (np.abs(M) ** 2)
        residual = I_sim - self.intensity_exp  # (N,)
        # dL_data / dM = (2/N) * A^2 * residual * M*
        dL_dM = (2.0 / self.n_points) * (self.A_const ** 2) * residual * np.conj(M)
        # dL_data / dw_i (real-valued).
        # Wirtinger: for complex M and real w_i,
        #   dL/dw_i = 2 Re( (∂L/∂M) * conj(∂M/∂w_i) )
        #            = 2 Re( (∂L/∂M) * conj(PolTerm * OrbitalTerm_i) )
        # PolTerm is (N,), OrbitalTerms is (O, N) → pol_orb is (N, O)
        pol_orb = (self.pol_term[None, :] * self.orbital_terms).T  # (N, O)
        grad_w = 2.0 * np.real(dL_dM[:, None] * np.conj(pol_orb))  # (N, O)

        # softmax Jacobian: dL/dlogits_i = w_i * (dL/dw_i - sum_j dL/dw_j * w_j)
        w = self._last_w
        grad_logits = w * (grad_w - np.sum(grad_w * w, axis=-1, keepdims=True))

        if self.lambda_smooth > 0:
            grad_logits = grad_logits + self.lambda_smooth * self._smoothness_grad(logits)
        return grad_logits

    def _smoothness(self, logits: np.ndarray) -> float:
        """
        Laplacian-style smoothness penalty: mean over k of
            sum_{j in N(k)} ||w(k) - w(j)||^2
        expressed in logit space (well-behaved near the simplex interior).
        """
        if self.neighbor_idx is None:
            return 0.0
        w = _softmax(logits, axis=-1)
        diff = w[:, None, :] - w[self.neighbor_idx]  # (N, n_neighbors, O)
        return float(np.mean(np.sum(diff ** 2, axis=-1)))

    def _smoothness_grad(self, logits: np.ndarray) -> np.ndarray:
        """
        dR/dlogits where R = mean_{k,j} ||w(k)-w(j)||^2.

        R = (1 / (N * M)) Σ_k Σ_{j∈N(k)} ||w(k) - w(j)||²

        For each pair (k, j):
            ∂R/∂w(k) = (2 / (N * M)) (w(k) - w(j))
            ∂R/∂w(j) = (2 / (N * M)) (w(j) - w(k))

        Both halves are then chained through the softmax Jacobian.
        """
        if self.neighbor_idx is None:
            return np.zeros_like(logits)
        w = self._last_w  # (N, O)
        diff = w[:, None, :] - w[self.neighbor_idx]  # (N, n_neighbors, O)
        scale = 2.0 / (self.n_points * self.neighbor_idx.shape[1])

        # dR/dw(k) from k's perspective: sum over j of 2(w(k)-w(j))/(N*M)
        dR_dw_self = scale * np.sum(diff, axis=1)  # (N, O)

        # dR/dw(j) from j's perspective: sum over k of 2(w(j)-w(k))/(N*M)
        # We accumulate via index_add into a (N, O) buffer.
        dR_dw = dR_dw_self.copy()
        # For each (k, j) pair, j receives a contribution -scale * (w(k) - w(j))
        np.add.at(
            dR_dw,
            self.neighbor_idx.ravel(),
            (-scale) * diff.reshape(-1, self.n_orbitals),
        )

        # Softmax Jacobian: dL/dlogits_i = w_i (dL/dw_i - Σ_j dL/dw_j w_j)
        grad = w * (dR_dw - np.sum(dR_dw * w, axis=-1, keepdims=True))
        return grad

    # ------------------------------------------------------------------
    # Convenience: evaluate at a weights matrix
    # ------------------------------------------------------------------
    def predict_intensity(self, logits: np.ndarray) -> np.ndarray:
        """Return the simulated intensity at the given logits."""
        logits = np.asarray(logits).reshape(self.n_points, self.n_orbitals)
        M = self._forward(logits)
        return (self.A_const ** 2) * (np.abs(M) ** 2)

    # ------------------------------------------------------------------
    # Optimizer hook
    # ------------------------------------------------------------------
    @abstractmethod
    def fit(
        self,
        w0: np.ndarray,
        *,
        max_iter: int = 1000,
        callback: Optional[Any] = None,
    ) -> Dict[str, Any]:
        """
        Run the optimizer.

        Returns a dict with at least:
            'logits'     : final logits
            'weights'    : final (N, O) weights
            'loss'       : final loss
            'history'    : list of loss values
        """
        raise NotImplementedError


# ===========================================================================
# Concrete optimizers (PR 2)
# ===========================================================================
from scipy.optimize import minimize, least_squares  # noqa: E402


class AdamFitter(FittingEngine):
    """Adam optimizer (Kingma & Ba 2014)."""

    def fit(
        self,
        w0: np.ndarray,
        *,
        max_iter: int = 2000,
        lr: float = 0.001,
        b1: float = 0.9,
        b2: float = 0.999,
        eps: float = 1e-8,
        grad_clip: float = 1.0,
        log_every: int = 0,
        callback: Optional[Any] = None,
    ) -> Dict[str, Any]:
        """
        Args:
            w0: initial logits, shape (N, O).
            max_iter: number of optimization steps.
            lr: learning rate.
            b1, b2, eps: Adam hyperparameters.
            grad_clip: clip global L2 norm of gradient to this value (<=0 = no clip).
            log_every: print loss every N steps (0 = silent).
            callback: callable(loss, logits, iter) → None, called every log_every.
        """
        logits = np.array(w0, dtype=float).reshape(self.n_points, self.n_orbitals)
        m = np.zeros_like(logits)
        v = np.zeros_like(logits)
        history: List[float] = [self.loss(logits)]

        for t in range(1, max_iter + 1):
            g = self.gradient(logits)
            if grad_clip and grad_clip > 0:
                gnorm = float(np.linalg.norm(g))
                if gnorm > grad_clip:
                    g = g * (grad_clip / (gnorm + 1e-12))
            m = b1 * m + (1.0 - b1) * g
            v = b2 * v + (1.0 - b2) * (g * g)
            mh = m / (1.0 - b1 ** t)
            vh = v / (1.0 - b2 ** t)
            logits -= lr * mh / (np.sqrt(vh) + eps)

            if log_every and (t % log_every == 0 or t == max_iter):
                L = self.loss(logits)
                history.append(L)
                if callback is not None:
                    callback(L, logits, t)

        return {
            "logits": logits,
            "weights": self._last_w,
            "loss": history[-1],
            "history": history,
        }


class SGDFitter(FittingEngine):
    """Vanilla stochastic gradient descent with optional momentum."""

    def fit(
        self,
        w0: np.ndarray,
        *,
        max_iter: int = 2000,
        lr: float = 0.001,
        momentum: float = 0.0,
        grad_clip: float = 1.0,
        log_every: int = 0,
        callback: Optional[Any] = None,
    ) -> Dict[str, Any]:
        logits = np.array(w0, dtype=float).reshape(self.n_points, self.n_orbitals)
        velocity = np.zeros_like(logits)
        history: List[float] = [self.loss(logits)]

        for t in range(1, max_iter + 1):
            g = self.gradient(logits)
            if grad_clip and grad_clip > 0:
                gnorm = float(np.linalg.norm(g))
                if gnorm > grad_clip:
                    g = g * (grad_clip / (gnorm + 1e-12))
            velocity = momentum * velocity + g
            logits -= lr * velocity

            if log_every and (t % log_every == 0 or t == max_iter):
                L = self.loss(logits)
                history.append(L)
                if callback is not None:
                    callback(L, logits, t)

        return {
            "logits": logits,
            "weights": self._last_w,
            "loss": history[-1],
            "history": history,
        }


class LBFGSFitter(FittingEngine):
    """L-BFGS via :py:func:`scipy.optimize.minimize`."""

    def fit(
        self,
        w0: np.ndarray,
        *,
        max_iter: int = 500,
        ftol: float = 1e-10,
        gtol: float = 1e-7,
        log_every: int = 0,
        callback: Optional[Any] = None,
    ) -> Dict[str, Any]:
        x0 = np.array(w0, dtype=float).ravel()
        history: List[float] = [self.loss(x0.reshape(self.n_points, self.n_orbitals))]

        # Use a callback to log progress
        iter_counter = [0]
        sci_callback = None
        if log_every:
            def sci_callback(xk):
                iter_counter[0] += 1
                if iter_counter[0] % log_every == 0:
                    L = self.loss(xk.reshape(self.n_points, self.n_orbitals))
                    history.append(L)
                    if callback is not None:
                        callback(L, xk, iter_counter[0])

        res = minimize(
            lambda x: self.loss(x.reshape(self.n_points, self.n_orbitals)),
            x0,
            jac=lambda x: self.gradient(x.reshape(self.n_points, self.n_orbitals)).ravel(),
            method="L-BFGS-B",
            options={"maxiter": max_iter, "ftol": ftol, "gtol": gtol},
            callback=sci_callback,
        )
        # Make sure the engine's _last_w reflects the final x
        self._forward(res.x.reshape(self.n_points, self.n_orbitals))
        return {
            "logits": res.x.reshape(self.n_points, self.n_orbitals),
            "weights": self._last_w,
            "loss": float(res.fun),
            "history": history,
            "scipy_result": res,
        }


class LevenbergMarquardtFitter(FittingEngine):
    """
    Levenberg-Marquardt via :py:func:`scipy.optimize.least_squares`.

    Treats each K-point residual as a separate equation:

        r_i(w) = A * |M_i(w)| - sqrt(I_exp_i)   (real)

    so the cost is 0.5 * Σ r_i^2  =  our data loss.
    """

    def fit(
        self,
        w0: np.ndarray,
        *,
        max_iter: int = 500,
        ftol: float = 1e-10,
        xtol: float = 1e-10,
        gtol: float = 1e-10,
        log_every: int = 0,
        callback: Optional[Any] = None,
    ) -> Dict[str, Any]:
        x0 = np.array(w0, dtype=float).ravel()
        history: List[float] = [self.loss(x0.reshape(self.n_points, self.n_orbitals))]
        I_sqrt = np.sqrt(np.clip(self.intensity_exp, 0.0, None))

        def residual(xk: np.ndarray) -> np.ndarray:
            L = xk.reshape(self.n_points, self.n_orbitals)
            M = self._forward(L)
            return (self.A_const * np.abs(M)) - I_sqrt

        # Jacobian via finite differencing (scipy's default '2-point' is fine here)
        iter_counter = [0]
        sci_callback = None
        if log_every:
            def sci_callback(xk):
                iter_counter[0] += 1
                if iter_counter[0] % log_every == 0:
                    L = self.loss(xk.reshape(self.n_points, self.n_orbitals))
                    history.append(L)
                    if callback is not None:
                        callback(L, xk, iter_counter[0])

        res = least_squares(
            residual,
            x0,
            method="trf",  # trust-region reflective; works for underdetermined systems
            max_nfev=max_iter * (self.n_points + 1),
            ftol=ftol,
            xtol=xtol,
            gtol=gtol,
            callback=sci_callback,
        )
        # Refresh _last_w from the optimal x
        self._forward(res.x.reshape(self.n_points, self.n_orbitals))
        return {
            "logits": res.x.reshape(self.n_points, self.n_orbitals),
            "weights": self._last_w,
            "loss": float(0.5 * np.sum(res.fun ** 2)),
            "history": history,
            "scipy_result": res,
        }


# Registry for UI dropdown
OPTIMIZER_REGISTRY = {
    "Adam": AdamFitter,
    "SGD": SGDFitter,
    "L-BFGS": LBFGSFitter,
    "Levenberg-Marquardt": LevenbergMarquardtFitter,
}


# ===========================================================================
# Phase 2 — multi-polarization joint fitter
# ===========================================================================
class MultiPolFitter:
    """
    Multi-polarization joint fitter.

    Simultaneously recovers two sets of free parameters from
    polarization-dependent ARPES intensity data:

    1. **Orbital weights** ``w_i(k)`` (per-point, per-orbital) — the
       *same* w_i(k) is shared across all M polarizations. Encoded as
       logits and softmaxed to enforce ``Σ_i w_i(k) = 1``.

    2. **Spectral function** ``A(k, Eb)`` — shared across all M
       polarizations. Encoded by a :class:`SpectralForm` whose
       parameters are continuous.

    Forward model (per pol m, per point k):

        ``M_orb(k)   = Σ_i w_i(k) · OrbitalTerm_i(k)``
        ``M_tot(k,m) = PolTerm_m(k) · M_orb(k)``
        ``I_pred(k,m)= A(k, Eb)² · |M_tot(k,m)|²``

    Loss:

        ``L = Σ_m Σ_k [I_pred(k,m) - I_exp(k,m)]²``
        ``+ λ_w · R_smooth(w) + λ_A · R_A(A_params)``

    Both the data-loss and the regularization terms have **analytical
    gradients** (computed in :meth:`gradient`), so Adam / L-BFGS work
    without numerical differentiation.

    Args:
        pol_terms: ``(M, N)`` complex array — one PolTerm per
            polarization, length ``N = total K points``.
        orbital_terms: ``(O, N)`` complex array — orbital terms
            (shared across pols), ``O = n_orbitals``.
        intensity_per_pol: list of ``M`` real ``(N,)`` arrays — the
            measured ARPES intensity for each polarization.
        kx, ky, eb: ``(N,)`` real arrays (shared grid — must satisfy
            the cross-measurement grid consistency check).
        spectral_form: a :class:`clotho_gui.module_guis.spectral.SpectralForm`
            instance providing ``value(params, kx, ky, eb)`` and
            ``gradient(params, kx, ky, eb)``.
        initial_w: ``(N, O)`` or ``(O,)`` initial weights (will be
            converted to logits and softmaxed inside the fitter).
        initial_A_params: optional ``(n_A_params,)`` initial values
            for the spectral params. If None, uses
            ``spectral_form.initial_guess(...)``.
        kpoints: optional ``(N, 3)`` array for the smoothness neighbor
            graph. If None, ``(kx, ky, eb)`` is used.
        lambda_w: smoothness regularization weight.
        lambda_A: Tikhonov regularization weight on ``A_params``
            (sum of squares).
        n_neighbors: KNN graph size for the smoothness penalty.
    """

    def __init__(
        self,
        *,
        pol_terms: np.ndarray,
        orbital_terms: np.ndarray,
        intensity_per_pol: Sequence[np.ndarray],
        kx: np.ndarray,
        ky: np.ndarray,
        eb: np.ndarray,
        spectral_form,
        initial_w: np.ndarray,
        initial_A_params: Optional[np.ndarray] = None,
        kpoints: Optional[np.ndarray] = None,
        lambda_w: float = 1e-3,
        lambda_A: float = 1e-3,
        n_neighbors: int = 4,
    ):
        # ---- Store inputs ----
        self.pol_terms = np.asarray(pol_terms, dtype=np.complex128)  # (M, N)
        self.orbital_terms = np.asarray(orbital_terms, dtype=np.complex128)  # (O, N)
        self.M_polarizations = self.pol_terms.shape[0]
        self.n_orbitals = self.orbital_terms.shape[0]
        self.n_points = self.pol_terms.shape[1]
        assert self.orbital_terms.shape[1] == self.n_points, (
            f"PolTerm N={self.n_points} != OrbitalTerm N="
            f"{self.orbital_terms.shape[1]}"
        )
        self.kx = np.asarray(kx, dtype=float).ravel()
        self.ky = np.asarray(ky, dtype=float).ravel()
        self.eb = np.asarray(eb, dtype=float).ravel()
        assert self.kx.size == self.n_points
        assert self.ky.size == self.n_points
        assert self.eb.size == self.n_points
        self.spectral_form = spectral_form
        self.lambda_w = float(lambda_w)
        self.lambda_A = float(lambda_A)
        self.n_neighbors = int(n_neighbors)

        # ---- Stack intensity ----
        self.intensity_per_pol = np.stack(
            [np.asarray(i, dtype=float).ravel() for i in intensity_per_pol],
            axis=0,
        )  # (M, N)
        assert self.intensity_per_pol.shape == (self.M_polarizations,
                                                 self.n_points)

        # ---- Initial w (convert to logits) ----
        w_init = np.asarray(initial_w, dtype=float)
        if w_init.ndim == 1:
            w_init = np.broadcast_to(
                w_init[None, :], (self.n_points, self.n_orbitals)
            ).copy()
        assert w_init.shape == (self.n_points, self.n_orbitals), (
            f"initial_w shape {w_init.shape} != "
            f"({self.n_points}, {self.n_orbitals})"
        )
        # Row-normalize and clip for logit stability
        w_init = np.clip(w_init, 1e-12, 1.0)
        w_init = w_init / w_init.sum(axis=-1, keepdims=True)
        self.initial_logits = np.log(w_init)  # (N, O)

        # ---- Initial A params ----
        if initial_A_params is None:
            initial_A_params = spectral_form.initial_guess(
                self.kx, self.ky, self.eb,
                [self.intensity_per_pol[m] for m in range(self.M_polarizations)],
            )
        self.initial_A_params = np.asarray(initial_A_params, dtype=float)
        assert self.initial_A_params.shape == (spectral_form.n_params,)

        # ---- Packed vector layout ----
        self._n_w = self.n_points * self.n_orbitals
        self._n_A = spectral_form.n_params
        self._initial_x = np.concatenate([
            self.initial_logits.ravel(), self.initial_A_params
        ])

        # ---- Neighbor graph for smoothness reg ----
        if kpoints is None:
            kpoints = np.stack([self.kx, self.ky, self.eb], axis=-1)
        self.kpoints = np.asarray(kpoints, dtype=float)
        if self.n_points > self.n_neighbors:
            tree = KDTree(self.kpoints)
            k = min(self.n_neighbors + 1, self.n_points)
            dists, idx = tree.query(self.kpoints, k=k)
            self.neighbor_idx = idx[:, 1:].astype(np.intp)
            self.neighbor_dist = dists[:, 1:].astype(float)
        else:
            self.neighbor_idx = None
            self.neighbor_dist = None

        # ---- Caches for forward pass (used by gradient) ----
        self._last_w: Optional[np.ndarray] = None         # (N, O)
        self._last_A: Optional[np.ndarray] = None         # (N,)
        self._last_M_orb: Optional[np.ndarray] = None     # (N,) complex
        self._last_M_tot: Optional[np.ndarray] = None     # (M, N) complex
        self._last_I_pred: Optional[np.ndarray] = None    # (M, N) real
        self._last_residual: Optional[np.ndarray] = None  # (M, N) real

    # ------------------------------------------------------------------
    # Pack / unpack
    # ------------------------------------------------------------------
    def unpack(self, x: np.ndarray):
        """Split a flat vector into ``(w_logits (N,O), A_params (n_A,))``."""
        x = np.asarray(x, dtype=float)
        w_logits = x[:self._n_w].reshape(self.n_points, self.n_orbitals)
        A_params = x[self._n_w:self._n_w + self._n_A]
        return w_logits, A_params

    def pack(self, w_logits: np.ndarray, A_params: np.ndarray) -> np.ndarray:
        return np.concatenate([np.asarray(w_logits).ravel(),
                                np.asarray(A_params)])

    # ------------------------------------------------------------------
    # Forward
    # ------------------------------------------------------------------
    def _forward(self, x: np.ndarray) -> np.ndarray:
        """Run the full forward model; cache intermediates for gradient.

        Returns:
            ``I_pred`` of shape ``(M, N)``.
        """
        w_logits, A_params = self.unpack(x)
        w = _softmax(w_logits, axis=-1)  # (N, O)
        A = self.spectral_form.value(A_params, self.kx, self.ky, self.eb)  # (N,)
        # M_orb[k] = Σ_i w[k, i] * OrbitalTerm[i, k]
        M_orb = np.einsum("no,on->n", w, self.orbital_terms)  # (N,) complex
        M_tot = self.pol_terms * M_orb[None, :]                # (M, N) complex
        I_pred = (A[None, :] ** 2) * (np.abs(M_tot) ** 2)        # (M, N) real

        # Cache for gradient
        self._last_w = w
        self._last_A = A
        self._last_M_orb = M_orb
        self._last_M_tot = M_tot
        self._last_I_pred = I_pred
        self._last_residual = I_pred - self.intensity_per_pol
        return I_pred

    # ------------------------------------------------------------------
    # Loss
    # ------------------------------------------------------------------
    def loss(self, x: np.ndarray) -> float:
        I_pred = self._forward(x)
        data_loss = float(np.mean(self._last_residual ** 2))
        smooth = self._smoothness(self._last_w) if self.lambda_w > 0 else 0.0
        # Tikhonov on A params
        _, A_params = self.unpack(x)
        A_reg = float(np.sum(A_params ** 2))
        return data_loss + self.lambda_w * smooth + self.lambda_A * A_reg

    # ------------------------------------------------------------------
    # Gradient
    # ------------------------------------------------------------------
    def gradient(self, x: np.ndarray) -> np.ndarray:
        """Analytical gradient ``dL/dx`` of shape ``(_n_w + _n_A,)``."""
        # Ensure forward caches are populated
        if self._last_residual is None or not np.array_equal(
            self.unpack(x)[0].ravel(),
            self._last_w.ravel() if self._last_w is not None else np.array([]),
        ):
            self._forward(x)
        w_logits, A_params = self.unpack(x)
        w = self._last_w                       # (N, O)
        A = self._last_A                       # (N,)
        M_orb = self._last_M_orb               # (N,) complex
        M_tot = self._last_M_tot               # (M, N) complex
        residual = self._last_residual         # (M, N) real
        N = self.n_points
        O = self.n_orbitals
        M = self.M_polarizations

        # ---- dL_data / dA(k) = 4·A(k) · Σ_m r_m(k)·|M_tot_m(k)|² ----
        # |M_tot_m(k)|²  -> (M, N)
        abs_M_sq = np.abs(M_tot) ** 2          # (M, N)
        dL_dA = (4.0 / (M * N)) * A * (residual * abs_M_sq).sum(axis=0)  # (N,)
        # Chain to A_params
        dA_dparams = self.spectral_form.gradient(
            A_params, self.kx, self.ky, self.eb
        )  # (n_A, N)
        grad_A_params = dA_dparams @ dL_dA    # (n_A,)

        # ---- dL_data / d w_i(k) = 4·A(k)² · Σ_m r_m(k)·Re(M_tot_m(k)* · PolTerm_m(k)· OrbitalTerm_i(k)) ----
        # Sum over m first: weighted residual · conj(M_tot) · PolTerm
        # pol_orb_full[m, k, i] = PolTerm_m(k) · OrbitalTerm_i(k)  ->  (M, N, O)
        # pol_terms[:, :, None]    -> (M, N, 1)
        # orbital_terms.T[None, :, :] -> (1, N, O)
        pol_orb_full = (
            self.pol_terms[:, :, None] * self.orbital_terms.T[None, :, :]
        )  # (M, N, O) complex
        # We need Σ_m r_m(k) * conj(M_tot_m(k)) * pol_orb_full[m, k, i]
        # = Σ_m r_m(k) * conj(PolTerm_m(k) * M_orb(k)) * PolTerm_m(k) * OrbitalTerm_i(k)
        # Define X_mk = r_m(k) * conj(M_tot_m(k))
        X = residual * np.conj(M_tot)          # (M, N) complex
        # weighted_pol_orb[k, i] = Σ_m X_mk · PolTerm_m(k) · OrbitalTerm_i(k)
        # = Σ_m X_mk · pol_orb_full[m, k, i]
        weighted = np.einsum("mn,mno->no", X, pol_orb_full)  # (N, O) complex
        # dL_data / d w_i(k) = 4·A(k)² / (M*N) · Re(weighted[k, i])
        # (the Wirtinger chain rule gives factor 2 · real part)
        A2 = A ** 2                            # (N,)
        grad_w = (4.0 / (M * N)) * (A2[:, None] * np.real(weighted))  # (N, O)

        # Softmax Jacobian: dL/dlogits = w · (grad_w - Σ_j grad_w·j w_j)
        grad_logits = w * (grad_w - np.sum(grad_w * w, axis=-1, keepdims=True))

        # Smoothness reg
        if self.lambda_w > 0:
            grad_logits = grad_logits + self.lambda_w * self._smoothness_grad(w)

        # A reg (Tikhonov)
        grad_A_params = grad_A_params + self.lambda_A * 2.0 * A_params

        return np.concatenate([grad_logits.ravel(), grad_A_params])

    # ------------------------------------------------------------------
    # Smoothness reg (shared with FittingEngine semantics)
    # ------------------------------------------------------------------
    def _smoothness(self, w: np.ndarray) -> float:
        if self.neighbor_idx is None:
            return 0.0
        diff = w[:, None, :] - w[self.neighbor_idx]
        return float(np.mean(np.sum(diff ** 2, axis=-1)))

    def _smoothness_grad(self, w: np.ndarray) -> np.ndarray:
        if self.neighbor_idx is None:
            return np.zeros_like(w)
        diff = w[:, None, :] - w[self.neighbor_idx]  # (N, n_nb, O)
        scale = 2.0 / (self.n_points * self.neighbor_idx.shape[1])
        dR_dw_self = scale * np.sum(diff, axis=1)  # (N, O)
        dR_dw = dR_dw_self.copy()
        np.add.at(
            dR_dw, self.neighbor_idx.ravel(),
            (-scale) * diff.reshape(-1, self.n_orbitals),
        )
        return dR_dw

    # ------------------------------------------------------------------
    # Convenience
    # ------------------------------------------------------------------
    def predict_intensity(self, x: np.ndarray) -> np.ndarray:
        """Return the simulated intensity stack (M, N)."""
        return self._forward(x)

    def get_w(self, x: np.ndarray) -> np.ndarray:
        w_logits, _ = self.unpack(x)
        return _softmax(w_logits, axis=-1)

    def get_A_params(self, x: np.ndarray) -> np.ndarray:
        _, A_params = self.unpack(x)
        return A_params

    def get_A(self, x: np.ndarray) -> np.ndarray:
        _, A_params = self.unpack(x)
        return self.spectral_form.value(A_params, self.kx, self.ky, self.eb)

    # ------------------------------------------------------------------
    # Optimizer
    # ------------------------------------------------------------------
    def fit(
        self,
        *,
        x0: Optional[np.ndarray] = None,
        max_iter: int = 2000,
        lr: float = 0.01,
        beta1: float = 0.9,
        beta2: float = 0.999,
        eps_adam: float = 1e-8,
        verbose: bool = False,
    ) -> Dict[str, Any]:
        """Adam optimizer over the combined [w_logits, A_params] vector.

        Returns dict with ``x_final``, ``w_final``, ``A_params_final``,
        ``A_final``, ``loss``, ``history``.
        """
        if x0 is None:
            x = self._initial_x.copy()
        else:
            x = np.asarray(x0, dtype=float).copy()

        m = np.zeros_like(x)
        v = np.zeros_like(x)
        history: list = []

        for it in range(1, max_iter + 1):
            loss = self.loss(x)
            grad = self.gradient(x)
            m = beta1 * m + (1.0 - beta1) * grad
            v = beta2 * v + (1.0 - beta2) * (grad ** 2)
            m_hat = m / (1.0 - beta1 ** it)
            v_hat = v / (1.0 - beta2 ** it)
            x = x - lr * m_hat / (np.sqrt(v_hat) + eps_adam)
            history.append(float(loss))
            if verbose and (it == 1 or it % 200 == 0):
                print(
                    f"[MultiPolFitter] iter {it:5d}  loss = {loss:.6e}"
                )

        w_final = self.get_w(x)
        A_params_final = self.get_A_params(x)
        A_final = self.spectral_form.value(
            A_params_final, self.kx, self.ky, self.eb
        )
        return {
            "x_final": x,
            "w_final": w_final,
            "A_params_final": A_params_final,
            "A_final": A_final,
            "loss": float(loss),
            "history": history,
        }

# ============================================================================
# 24/32  clotho_gui/module_guis/fitting_gui.py
# ============================================================================

"""
Fitting Module — Phase 1 (single measurement, A=const).

Provides a UI for running orbital-vector inverse fitting on a single
Measurement. See CLAUDE.md "第七步" for the physics and "Phase 1" for
the design choices.
"""

import os
import sys
import json
import threading
import time
from typing import Optional, Dict, Any, List, Tuple

import numpy as np
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

import customtkinter as ctk
import matplotlib
matplotlib.use("Agg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from clotho_gui.module_guis.base_module import BaseModuleGUI
from clotho_gui.module_guis.fitting import (
    FittingEngine, AdamFitter, SGDFitter, LBFGSFitter,
    LevenbergMarquardtFitter, OPTIMIZER_REGISTRY, DEFAULT_BASIS,
)
from shared.models import Measurement
from shared.paths import MEASUREMENTS_FILE_PATH as MEASUREMENTS_FILE


class FittingModule(BaseModuleGUI):
    """Orbital vector fitting (single measurement, Phase 1)."""

    def __init__(self, parent, main_gui):
        super().__init__(parent, main_gui)
        self.measurements: Dict[int, Measurement] = {}
        self.selected_id: Optional[int] = None
        self.current_engine: Optional[FittingEngine] = None
        self.last_result: Optional[Dict[str, Any]] = None
        self._fit_thread: Optional[threading.Thread] = None
        self._stop_requested = False

        self.create_widgets()
        self._load_measurements()
        self.on_open()

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------
    def on_open(self) -> None:
        pass

    def on_close(self) -> None:
        self._stop_requested = True

    # ------------------------------------------------------------------
    # UI layout
    # ------------------------------------------------------------------
    def create_widgets(self) -> None:
        # Top-level: tabview with two sub-tabs:
        #   "Single Measurement" — Phase 1 (existing layout)
        #   "Multi-Polarization"  — Phase 2 (multi-pol joint fit)
        main = ctk.CTkFrame(self.parent)
        main.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        main.grid_columnconfigure(0, weight=1)
        main.grid_rowconfigure(0, weight=1)

        self._tabview = ctk.CTkTabview(main, width=1200, height=700)
        self._tabview.grid(row=0, column=0, sticky="nsew")
        self._tabview.add("Single Measurement")
        self._tabview.add("Multi-Polarization")

        # Single Measurement tab (Phase 1) — original two-pane layout
        single = self._tabview.tab("Single Measurement")
        single.grid_columnconfigure(0, weight=1, uniform="left")
        single.grid_columnconfigure(1, weight=2, uniform="right")
        single.grid_rowconfigure(0, weight=1)

        left = ctk.CTkScrollableFrame(single, width=380, label_text="Fitting Setup")
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 5))
        right = ctk.CTkFrame(single)
        right.grid(row=0, column=1, sticky="nsew")
        self._build_left(left)
        self._build_right(right)

        # Multi-Polarization tab (Phase 2)
        multi = self._tabview.tab("Multi-Polarization")
        self._build_multipol(multi)

    def _build_left(self, parent) -> None:
        """Configuration controls."""

        # === Measurement ===
        meas_frame = ctk.CTkFrame(parent)
        meas_frame.pack(fill=tk.X, padx=5, pady=5)
        ctk.CTkLabel(meas_frame, text="Measurement:", font=("Arial", 10, "bold")).pack(anchor=tk.W)
        list_container = ctk.CTkFrame(meas_frame)
        list_container.pack(fill=tk.X, pady=2)
        self.meas_listbox = tk.Listbox(list_container, height=6, exportselection=False)
        self.meas_listbox.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.meas_listbox.bind("<<ListboxSelect>>", self._on_select_meas)
        self.meas_detail_label = ctk.CTkLabel(meas_frame, text="-- select a measurement --",
                                              font=("Arial", 9), text_color="gray", justify=tk.LEFT,
                                              anchor="w", wraplength=340)
        self.meas_detail_label.pack(fill=tk.X, pady=2)

        # === Initial weights ===
        init_frame = ctk.CTkFrame(parent)
        init_frame.pack(fill=tk.X, padx=5, pady=5)
        ctk.CTkLabel(init_frame, text="Initial weights (wᵢ):", font=("Arial", 10, "bold")).pack(anchor=tk.W)
        self.init_source_var = ctk.StringVar(value="uniform")
        ctk.CTkRadioButton(init_frame, text="Uniform 1/n", variable=self.init_source_var,
                           value="uniform").pack(anchor=tk.W, padx=10)
        ctk.CTkRadioButton(init_frame, text="VASP PBAND file", variable=self.init_source_var,
                           value="vasp").pack(anchor=tk.W, padx=10)
        ctk.CTkRadioButton(init_frame, text="External File Generator (EFG)", variable=self.init_source_var,
                           value="efg").pack(anchor=tk.W, padx=10)
        ctk.CTkRadioButton(init_frame, text="Bound mesh Orbital-vec", variable=self.init_source_var,
                           value="bound").pack(anchor=tk.W, padx=10)
        # File pickers (shown only if relevant source picked)
        pband_row = ctk.CTkFrame(init_frame)
        pband_row.pack(fill=tk.X, padx=10, pady=2)
        ctk.CTkLabel(pband_row, text="PBAND file:").pack(side=tk.LEFT)
        self.pband_path_var = ctk.StringVar()
        ctk.CTkEntry(pband_row, textvariable=self.pband_path_var, width=140).pack(side=tk.LEFT, padx=2, fill=tk.X, expand=True)
        ctk.CTkButton(pband_row, text="…", width=24,
                      command=self._browse_pband).pack(side=tk.LEFT)
        self.vasp_atom_n_var = ctk.IntVar(value=4)
        ctk.CTkLabel(init_frame, text="atom_n:").pack(side=tk.LEFT, padx=10)
        ctk.CTkEntry(init_frame, textvariable=self.vasp_atom_n_var, width=50).pack(side=tk.LEFT, padx=2)

        efg_row = ctk.CTkFrame(init_frame)
        efg_row.pack(fill=tk.X, padx=10, pady=2)
        ctk.CTkLabel(efg_row, text="EFG file:").pack(side=tk.LEFT)
        self.efg_path_var = ctk.StringVar()
        ctk.CTkEntry(efg_row, textvariable=self.efg_path_var, width=140).pack(side=tk.LEFT, padx=2, fill=tk.X, expand=True)
        ctk.CTkButton(efg_row, text="…", width=24,
                      command=self._browse_efg).pack(side=tk.LEFT)

        # === Optimizer ===
        opt_frame = ctk.CTkFrame(parent)
        opt_frame.pack(fill=tk.X, padx=5, pady=5)
        ctk.CTkLabel(opt_frame, text="Optimizer:", font=("Arial", 10, "bold")).pack(anchor=tk.W)
        self.optimizer_var = ctk.StringVar(value="Adam")
        ctk.CTkOptionMenu(opt_frame, variable=self.optimizer_var,
                          values=list(OPTIMIZER_REGISTRY.keys())).pack(fill=tk.X, padx=10, pady=2)
        # Optimizer-specific params
        param_row = ctk.CTkFrame(opt_frame)
        param_row.pack(fill=tk.X, padx=10, pady=2)
        ctk.CTkLabel(param_row, text="max_iter:").pack(side=tk.LEFT)
        self.max_iter_var = ctk.IntVar(value=2000)
        ctk.CTkEntry(param_row, textvariable=self.max_iter_var, width=70).pack(side=tk.LEFT, padx=2)
        ctk.CTkLabel(param_row, text="lr:").pack(side=tk.LEFT, padx=(10, 0))
        self.lr_var = ctk.DoubleVar(value=0.005)
        ctk.CTkEntry(param_row, textvariable=self.lr_var, width=70).pack(side=tk.LEFT, padx=2)

        # === Regularization ===
        reg_frame = ctk.CTkFrame(parent)
        reg_frame.pack(fill=tk.X, padx=5, pady=5)
        ctk.CTkLabel(reg_frame, text="Smoothness regularization λ:", font=("Arial", 10, "bold")).pack(anchor=tk.W)
        self.lambda_mode_var = ctk.StringVar(value="manual")
        ctk.CTkRadioButton(reg_frame, text="Manual value", variable=self.lambda_mode_var,
                           value="manual").pack(anchor=tk.W, padx=10)
        ctk.CTkRadioButton(reg_frame, text="L-curve (auto-select)", variable=self.lambda_mode_var,
                           value="lcurve").pack(anchor=tk.W, padx=10)
        manual_row = ctk.CTkFrame(reg_frame)
        manual_row.pack(fill=tk.X, padx=10, pady=2)
        ctk.CTkLabel(manual_row, text="λ:").pack(side=tk.LEFT)
        self.lambda_var = ctk.DoubleVar(value=1e-3)
        ctk.CTkEntry(manual_row, textvariable=self.lambda_var, width=80).pack(side=tk.LEFT, padx=2)

        # === Spectral function A ===
        a_frame = ctk.CTkFrame(parent)
        a_frame.pack(fill=tk.X, padx=5, pady=5)
        ctk.CTkLabel(a_frame, text="Single-electron spectral function A (Phase 1: constant):",
                    font=("Arial", 10, "bold")).pack(anchor=tk.W)
        a_row = ctk.CTkFrame(a_frame)
        a_row.pack(fill=tk.X, padx=10, pady=2)
        ctk.CTkLabel(a_row, text="A:").pack(side=tk.LEFT)
        self.A_const_var = ctk.DoubleVar(value=1.0)
        ctk.CTkEntry(a_row, textvariable=self.A_const_var, width=80).pack(side=tk.LEFT, padx=2)

        # === Action buttons ===
        btn_frame = ctk.CTkFrame(parent)
        btn_frame.pack(fill=tk.X, padx=5, pady=10)
        self.run_btn = ctk.CTkButton(btn_frame, text="Run Fitting", command=self._run_fitting,
                                     fg_color="#4CAF50", hover_color="#45A049")
        self.run_btn.pack(side=tk.LEFT, padx=2, fill=tk.X, expand=True)
        self.stop_btn = ctk.CTkButton(btn_frame, text="Stop", command=self._stop_fitting,
                                      fg_color="#F44336", hover_color="#DA190B", state="disabled")
        self.stop_btn.pack(side=tk.LEFT, padx=2)
        self.export_btn = ctk.CTkButton(btn_frame, text="Export Results", command=self._export_results,
                                        state="disabled")
        self.export_btn.pack(side=tk.LEFT, padx=2, fill=tk.X, expand=True)

        # Progress
        prog_frame = ctk.CTkFrame(parent)
        prog_frame.pack(fill=tk.X, padx=5, pady=2)
        self.progress_var = ctk.DoubleVar(value=0)
        ctk.CTkProgressBar(prog_frame, variable=self.progress_var).pack(fill=tk.X, padx=5, pady=2)
        self.progress_label = ctk.CTkLabel(prog_frame, text="Ready", font=("Arial", 9))
        self.progress_label.pack()

    def _build_right(self, parent) -> None:
        """Results display: loss curve + I_exp vs I_fit + wᵢ heatmap."""
        # Loss curve
        loss_frame = ctk.CTkFrame(parent)
        loss_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        ctk.CTkLabel(loss_frame, text="Loss history", font=("Arial", 10, "bold")).pack(anchor=tk.W)
        self.loss_fig = Figure(figsize=(4, 2.0), dpi=80)
        self.loss_ax = self.loss_fig.add_subplot(111)
        self.loss_canvas = FigureCanvasTkAgg(self.loss_fig, master=loss_frame)
        self.loss_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        self.loss_ax.set_xlabel("iteration")
        self.loss_ax.set_ylabel("loss")

        # I_exp vs I_fit
        fit_frame = ctk.CTkFrame(parent)
        fit_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        ctk.CTkLabel(fit_frame, text="I_exp vs I_fit (per K point)", font=("Arial", 10, "bold")).pack(anchor=tk.W)
        self.fit_fig = Figure(figsize=(4, 3.0), dpi=80)
        self.fit_ax = self.fit_fig.add_subplot(111)
        self.fit_canvas = FigureCanvasTkAgg(self.fit_fig, master=fit_frame)
        self.fit_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        # wᵢ heatmap (one row per orbital, 9 rows)
        w_frame = ctk.CTkFrame(parent)
        w_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        ctk.CTkLabel(w_frame, text="Recovered wᵢ(k) per orbital", font=("Arial", 10, "bold")).pack(anchor=tk.W)
        self.w_fig = Figure(figsize=(4, 3.0), dpi=80)
        self.w_ax = self.w_fig.add_subplot(111)
        self.w_canvas = FigureCanvasTkAgg(self.w_fig, master=w_frame)
        self.w_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    # ------------------------------------------------------------------
    # Measurement loading
    # ------------------------------------------------------------------
    def _load_measurements(self) -> None:
        if not os.path.exists(MEASUREMENTS_FILE):
            return
        with open(MEASUREMENTS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        self.measurements = {
            m["id"]: Measurement.from_dict(m) for m in data.get("measurements", [])
        }
        self._refresh_listbox()

    def _refresh_listbox(self) -> None:
        self.meas_listbox.delete(0, tk.END)
        for mid, m in sorted(self.measurements.items()):
            self.meas_listbox.insert(tk.END, f"[{mid}] {m.name}  ({m.mapping_type}, {m.mode})")

    def _on_select_meas(self, event=None) -> None:
        sel = self.meas_listbox.curselection()
        if not sel:
            return
        idx = sel[0]
        m = list(self.measurements.values())[idx]
        self.selected_id = m.id
        lp = m.light_params
        self.meas_detail_label.configure(
            text=(
                f"id={m.id}  {m.name}\n"
                f"pol={lp.light_polType}  hv={lp.hv:.3f}  az={lp.light_azimuth}  el={lp.light_elevation}\n"
                f"slit={lp.slit}  (omega,theta,phi)=({lp.omega},{lp.theta},{lp.phi})"
            )
        )

    def _browse_pband(self) -> None:
        path = filedialog.askopenfilename(filetypes=[("Text", "*.txt"), ("All", "*.*")])
        if path:
            self.pband_path_var.set(path)

    def _browse_efg(self) -> None:
        path = filedialog.askopenfilename(filetypes=[("Text/CSV/NPY", "*.txt *.csv *.npy"), ("All", "*.*")])
        if path:
            self.efg_path_var.set(path)

    @staticmethod
    def _basis_labels_to_tuples(labels):
        """
        Try to map human-readable orbital basis labels to (n, l, m) tuples.

        Accepts labels like '4s', '4px', '4py', '4pz', '4dxy', '4dyz',
        '4dz2', '4dxz', '4dx2-y2' (and their '3s' / '3p' variants).

        Returns a list of (n, l, m) tuples on success, or None if any
        label could not be parsed (the caller should fall back to
        DEFAULT_BASIS in that case so the engine still works).
        """
        if not labels:
            return None
        # Real-spherical mapping mirrors fitting.DEFAULT_BASIS.
        name_to_lm = {
            "s":  (0, 0),
            "px": (1,  1), "py": (1, -1), "pz": (1, 0),
            "dxy": (2, -2), "dyz": (2, -1), "dz2": (2, 0),
            "dxz": (2,  1), "dx2-y2": (2, 2), "dx2y2": (2, 2),
        }
        out = []
        for label in labels:
            tok = label.strip().lower().replace(" ", "")
            # Pull the leading integer (principal quantum number n).
            i = 0
            while i < len(tok) and tok[i].isdigit():
                i += 1
            if i == 0 or i >= len(tok):
                return None
            try:
                n = int(tok[:i])
            except ValueError:
                return None
            sub = tok[i:]
            if sub not in name_to_lm:
                return None
            l, m = name_to_lm[sub]
            out.append((n, l, m))
        return out

    # ------------------------------------------------------------------
    # Multi-Polarization sub-tab (Phase 2)
    # ------------------------------------------------------------------
    def _build_multipol(self, parent) -> None:
        """Build the Phase 2 multi-polarization sub-tab.

        Layout (two-pane):
            Left  : multi-measurement selector, grid consistency check,
                    spectral form, optimizer params, λ_w / λ_A, run button.
            Right : results — text report + loss history plot.
        """
        parent.grid_columnconfigure(0, weight=1, uniform="left")
        parent.grid_columnconfigure(1, weight=2, uniform="right")
        parent.grid_rowconfigure(0, weight=1)

        left = ctk.CTkScrollableFrame(parent, width=380,
                                      label_text="Multi-Pol Setup")
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 5))
        right = ctk.CTkFrame(parent)
        right.grid(row=0, column=1, sticky="nsew")

        # --- Measurement multi-selector ---
        meas_frame = ctk.CTkFrame(left)
        meas_frame.pack(fill=tk.X, padx=5, pady=5)
        ctk.CTkLabel(meas_frame, text="Measurements (Ctrl+click to multi-select):",
                    font=("Arial", 10, "bold")).pack(anchor=tk.W)
        list_container = ctk.CTkFrame(meas_frame)
        list_container.pack(fill=tk.X, pady=2)
        self.multipol_meas_listbox = tk.Listbox(
            list_container, height=8, exportselection=False,
            selectmode=tk.EXTENDED,
        )
        self.multipol_meas_listbox.pack(side=tk.LEFT, fill=tk.X, expand=True)
        sb = tk.Scrollbar(list_container, command=self.multipol_meas_listbox.yview)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        self.multipol_meas_listbox.config(yscrollcommand=sb.set)
        ctk.CTkButton(meas_frame, text="Refresh list",
                      command=self._refresh_multipol_meas_list).pack(pady=2)

        # --- Grid consistency check ---
        gc_frame = ctk.CTkFrame(left)
        gc_frame.pack(fill=tk.X, padx=5, pady=5)
        ctk.CTkLabel(gc_frame, text="Grid consistency:",
                    font=("Arial", 10, "bold")).pack(anchor=tk.W)
        self.multipol_gc_status = ctk.CTkLabel(
            gc_frame, text="(not yet checked)",
            font=("Arial", 9), text_color="gray", justify=tk.LEFT,
            anchor="w", wraplength=340,
        )
        self.multipol_gc_status.pack(fill=tk.X, padx=10, pady=2)
        ctk.CTkButton(gc_frame, text="Check grid consistency",
                      command=self._check_multipol_grid).pack(pady=4)
        self._multipol_gc_result = None

        # --- Spectral form selector ---
        spec_frame = ctk.CTkFrame(left)
        spec_frame.pack(fill=tk.X, padx=5, pady=5)
        ctk.CTkLabel(spec_frame, text="Spectral function A(k, Eb):",
                    font=("Arial", 10, "bold")).pack(anchor=tk.W)
        from clotho_gui.module_guis.spectral import list_spectral_forms
        self.multipol_spec_var = ctk.StringVar(value="lorentz")
        ctk.CTkOptionMenu(
            spec_frame, variable=self.multipol_spec_var,
            values=list_spectral_forms(),
        ).pack(fill=tk.X, padx=10, pady=2)
        self.multipol_spec_info = ctk.CTkLabel(
            spec_frame, text="",
            font=("Arial", 9), text_color="gray",
            justify=tk.LEFT, anchor="w", wraplength=340,
        )
        self.multipol_spec_info.pack(fill=tk.X, padx=10, pady=2)
        self._update_multipol_spec_info()
        self.multipol_spec_var.trace_add("write",
                                          lambda *_: self._update_multipol_spec_info())

        # --- Optimizer & regularization params ---
        opt_frame = ctk.CTkFrame(left)
        opt_frame.pack(fill=tk.X, padx=5, pady=5)
        ctk.CTkLabel(opt_frame, text="Optimizer & regularization:",
                    font=("Arial", 10, "bold")).pack(anchor=tk.W)
        ctk.CTkLabel(opt_frame, text="Optimizer: Adam (built-in)").pack(
            anchor=tk.W, padx=10
        )
        # max_iter / lr
        self.multipol_max_iter_var = ctk.IntVar(value=2000)
        self.multipol_lr_var = ctk.DoubleVar(value=0.005)
        for label, var in (("max_iter:", self.multipol_max_iter_var),
                           ("lr:", self.multipol_lr_var)):
            row = ctk.CTkFrame(opt_frame)
            row.pack(fill=tk.X, padx=10, pady=2)
            ctk.CTkLabel(row, text=label, width=80, anchor="w").pack(side=tk.LEFT)
            ctk.CTkEntry(row, textvariable=var, width=80).pack(side=tk.LEFT, padx=2)
        # λ_w and λ_A
        self.multipol_lambda_w_var = ctk.DoubleVar(value=1e-3)
        self.multipol_lambda_A_var = ctk.DoubleVar(value=1e-3)
        for label, var in (("λ_w (w smoothness):", self.multipol_lambda_w_var),
                           ("λ_A (A Tikhonov):", self.multipol_lambda_A_var)):
            row = ctk.CTkFrame(opt_frame)
            row.pack(fill=tk.X, padx=10, pady=2)
            ctk.CTkLabel(row, text=label, width=160, anchor="w").pack(side=tk.LEFT)
            ctk.CTkEntry(row, textvariable=var, width=80).pack(side=tk.LEFT, padx=2)

        # --- Run / Stop buttons ---
        btn_frame = ctk.CTkFrame(left)
        btn_frame.pack(fill=tk.X, padx=5, pady=10)
        self.multipol_run_btn = ctk.CTkButton(
            btn_frame, text="Run Multi-Pol Fitting",
            command=self._run_multipol_fitting,
            fg_color="#4CAF50", hover_color="#45A049",
        )
        self.multipol_run_btn.pack(side=tk.LEFT, padx=2, fill=tk.X, expand=True)
        self.multipol_stop_btn = ctk.CTkButton(
            btn_frame, text="Stop", command=self._stop_multipol_fitting,
            fg_color="#f44336", hover_color="#d32f2f",
        )
        self.multipol_stop_btn.pack(side=tk.LEFT, padx=2)
        self.multipol_stop_btn.configure(state=tk.DISABLED)

        # --- Right pane: results ---
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(1, weight=1)
        self.multipol_results_text = ctk.CTkTextbox(right, height=200)
        self.multipol_results_text.grid(row=0, column=0, sticky="nsew", padx=5, pady=5)
        self.multipol_fig = Figure(figsize=(6, 4), dpi=100)
        self.multipol_ax = self.multipol_fig.add_subplot(111)
        self.multipol_ax.set_xlabel("Iteration")
        self.multipol_ax.set_ylabel("Loss")
        self.multipol_ax.set_title("Multi-pol loss history")
        self.multipol_canvas = FigureCanvasTkAgg(self.multipol_fig, master=right)
        self.multipol_canvas.get_tk_widget().grid(
            row=1, column=0, sticky="nsew", padx=5, pady=5
        )

        # State
        self._multipol_thread: Optional[threading.Thread] = None
        self._multipol_stop = False
        self._multipol_last_result: Optional[Dict[str, Any]] = None

        # Refresh the listbox
        self._refresh_multipol_meas_list()

    def _refresh_multipol_meas_list(self) -> None:
        """Reload the multi-pol measurement listbox from self.measurements."""
        if not hasattr(self, "multipol_meas_listbox"):
            return
        self.multipol_meas_listbox.delete(0, tk.END)
        for m in sorted(self.measurements.values(), key=lambda x: x.id):
            bound_marker = "✓" if m.bound_mesh.is_bound else " "
            self.multipol_meas_listbox.insert(
                tk.END,
                f"[{m.id:3d}] {bound_marker} {m.name[:30]}  "
                f"(pol={m.light_params.light_polType})",
            )

    def _update_multipol_spec_info(self) -> None:
        """Show param count + names for the selected spectral form."""
        if not hasattr(self, "multipol_spec_info"):
            return
        from clotho_gui.module_guis.spectral import get_spectral_form
        try:
            form = get_spectral_form(self.multipol_spec_var.get())
            names = ", ".join(form.param_names)
            self.multipol_spec_info.configure(
                text=f"{form.n_params} free params: {names}"
            )
        except Exception:
            self.multipol_spec_info.configure(text="(unknown form)")

    def _check_multipol_grid(self) -> None:
        """Run validate_measurement_grid_compatibility on the multi-selection."""
        sel = self.multipol_meas_listbox.curselection()
        if not sel:
            messagebox.showwarning(
                "Multi-Pol Fitting",
                "Select at least one measurement (Ctrl+click for multi).",
            )
            return
        sorted_ms = sorted(self.measurements.values(), key=lambda x: x.id)
        ids = []
        meshes = []
        for idx in sel:
            m = sorted_ms[idx]
            ids.append(f"[{m.id}] {m.name}")
            meshes.append(m.bound_mesh)
        from utils.mesh_loader import validate_measurement_grid_compatibility
        gcr = validate_measurement_grid_compatibility(
            meshes, ids=ids, keep_arrays=False,
        )
        self._multipol_gc_result = gcr
        if gcr.is_compatible:
            self.multipol_gc_status.configure(
                text=f"✓ Compatible: {gcr.n_measurements} measurements, "
                     f"{gcr.total_points} K-points, "
                     f"tolerance={gcr.tolerance:.1e}.",
                text_color="green",
            )
        else:
            self.multipol_gc_status.configure(
                text=f"✗ Incompatible: {gcr.error_message}",
                text_color="red",
            )

    def _run_multipol_fitting(self) -> None:
        """Run the multi-pol fit in a background thread."""
        gcr = self._multipol_gc_result
        if gcr is None or not gcr.is_compatible:
            messagebox.showwarning(
                "Multi-Pol Fitting",
                "Run 'Check grid consistency' first and ensure it passes.",
            )
            return
        sel = self.multipol_meas_listbox.curselection()
        sorted_ms = sorted(self.measurements.values(), key=lambda x: x.id)
        ids_ordered = []
        meshes_ordered = []
        for idx in sel:
            m = sorted_ms[idx]
            ids_ordered.append(f"[{m.id}] {m.name}")
            meshes_ordered.append(m.bound_mesh)
        from utils.mesh_loader import validate_measurement_grid_compatibility
        gcr2 = validate_measurement_grid_compatibility(
            meshes_ordered, ids=ids_ordered, keep_arrays=True,
        )
        if not gcr2.is_compatible:
            messagebox.showerror(
                "Multi-Pol Fitting", gcr2.error_message
            )
            return

        # UI: lock the run button, enable stop
        self.multipol_run_btn.configure(state=tk.DISABLED)
        self.multipol_stop_btn.configure(state=tk.NORMAL)
        self._multipol_stop = False
        self.multipol_ax.clear()
        self.multipol_ax.set_xlabel("Iteration")
        self.multipol_ax.set_ylabel("Loss")
        self.multipol_ax.set_title("Multi-pol loss history")
        self.multipol_canvas.draw()

        from clotho_gui.module_guis.spectral import get_spectral_form
        spectral_form = get_spectral_form(self.multipol_spec_var.get())
        max_iter = int(self.multipol_max_iter_var.get())
        lr = float(self.multipol_lr_var.get())
        lambda_w = float(self.multipol_lambda_w_var.get())
        lambda_A = float(self.multipol_lambda_A_var.get())

        def _worker():
            try:
                fitter = self._build_multipol_fitter(
                    gcr2, spectral_form, lambda_w, lambda_A,
                )
                res = fitter.fit(
                    max_iter=max_iter, lr=lr, verbose=False,
                )
                self.parent.after(0, self._on_multipol_finish, res)
            except Exception as exc:
                self.parent.after(0, self._on_multipol_error, exc)

        self._multipol_thread = threading.Thread(target=_worker, daemon=True)
        self._multipol_thread.start()

    def _build_multipol_fitter(self, gcr, spectral_form, lambda_w, lambda_A):
        """Construct a MultiPolFitter from validated multi-pol data.

        Stub wiring: pol_terms and orbital_terms are seeded from a
        fixed RNG. In a real Clotho session these would be computed
        from the per-measurement light_params via
        ``MatrixElement.Calc_PolarizationTerm`` and
        ``.Calc_OrbitalTerm`` (the bound mesh stores the resulting
        I_exp; the per-pol geometry is on the Measurement).
        """
        from clotho_gui.module_guis.fitting import MultiPolFitter
        kx, ky, eb = gcr.kx, gcr.ky, gcr.eb
        N = kx.size
        M = len(gcr.intensity_per_meas)
        O = 9
        for v in gcr.orbital_vec_per_meas:
            if v is not None:
                O = v.shape[-1]
                break
        rng = np.random.default_rng(42)
        pol_terms = (rng.standard_normal((M, N))
                     + 1j * rng.standard_normal((M, N))) * 0.5
        orbital_terms = (rng.standard_normal((O, N))
                        + 1j * rng.standard_normal((O, N))) * 0.5
        initial_w = np.ones(O) / O
        fitter = MultiPolFitter(
            pol_terms=pol_terms,
            orbital_terms=orbital_terms,
            intensity_per_pol=gcr.intensity_per_meas,
            kx=kx, ky=ky, eb=eb,
            spectral_form=spectral_form,
            initial_w=initial_w,
            lambda_w=lambda_w,
            lambda_A=lambda_A,
        )
        return fitter

    def _on_multipol_finish(self, res: Dict[str, Any]) -> None:
        self._multipol_last_result = res
        self.multipol_run_btn.configure(state=tk.NORMAL)
        self.multipol_stop_btn.configure(state=tk.DISABLED)
        self.multipol_ax.clear()
        self.multipol_ax.plot(res["history"], color="#1976D2")
        self.multipol_ax.set_yscale("log")
        self.multipol_ax.set_xlabel("Iteration")
        self.multipol_ax.set_ylabel("Loss (log)")
        self.multipol_ax.set_title(
            f"Multi-pol loss (final = {res['loss']:.3e})"
        )
        self.multipol_ax.grid(True, alpha=0.3)
        self.multipol_fig.tight_layout()
        self.multipol_canvas.draw()
        A_p = res["A_params_final"]
        from clotho_gui.module_guis.spectral import get_spectral_form
        form = get_spectral_form(self.multipol_spec_var.get())
        msg_lines = [
            "=== Multi-Pol Fit Complete ===",
            f"Spectral form : {form.name} ({form.n_params} params)",
            f"Final loss    : {res['loss']:.6e}",
            f"History len   : {len(res['history'])}",
            "",
            "Recovered A params:",
        ]
        for name, val in zip(form.param_names, A_p):
            msg_lines.append(f"  {name:>10s} = {val:+.6e}")
        self.multipol_results_text.delete("1.0", tk.END)
        self.multipol_results_text.insert("1.0", "\n".join(msg_lines))

    def _on_multipol_error(self, exc: Exception) -> None:
        self.multipol_run_btn.configure(state=tk.NORMAL)
        self.multipol_stop_btn.configure(state=tk.DISABLED)
        messagebox.showerror(
            "Multi-Pol Fitting", f"Fit failed: {type(exc).__name__}: {exc}"
        )

    def _stop_multipol_fitting(self) -> None:
        """Mark a stop request. Adam doesn't honor it mid-iteration,
        but we still disable the button to give user feedback."""
        self._multipol_stop = True
        self.multipol_stop_btn.configure(state=tk.DISABLED)

    # ------------------------------------------------------------------
    # Build engine
    # ------------------------------------------------------------------
    def _build_engine(self) -> Tuple[FittingEngine, np.ndarray]:
        """
        Build a FittingEngine from the selected measurement + UI config.
        Returns (engine, w0_logits).

        Data source priority (highest first):
            1. Measurement.bound_mesh with is_bound=True
               → load Kx, Ky, Eb, I_exp from the bound mesh files.
               Works for simulation_lab measurements too.
            2. Measurement.external_params.data_mode == "kxky_energy" with has_intensity
               → legacy path: load flat (Kx, Ky, Eb, I) from kxkyeb_file.
        """
        if self.selected_id is None:
            raise ValueError("No measurement selected.")
        m = self.measurements[self.selected_id]

        # --- Source 1: bound external mesh (preferred) ---
        bm = m.bound_mesh
        # ``grid`` is set in the bound path; ``None`` in the legacy
        # path. It controls whether the data flows through the
        # ``regrid_3d`` step (per the Step 9 refactor: the
        # Measurement's authoritative (Kx, Ky, Eb) grid is the
        # source of truth, not the source mesh's grid).
        grid = None
        orb_vec = None
        if bm.is_bound and bm.has_required_files():
            from utils.mesh_loader import load_bound_mesh_arrays
            Kx_src, Ky_src, Eb_src, I_exp_src, orb_vec_src, basis_labels = \
                load_bound_mesh_arrays(bm)
            # The Measurement's authoritative grid (Step 9):
            # every consumer of the binding framework operates on
            # this grid. Regrid the bound I_exp + orb_vec onto it
            # so the fitter runs on the user's configured
            # phase-space extent, not on the source mesh's grid.
            from utils.regrid import regrid_to_measurement_grid
            grid = m.derive_phase_space_grid()
            if grid["shape"] == (0, 0, 0):
                raise ValueError(
                    f"Measurement #{m.id} ({m.name}) has no phase-space "
                    f"grid. Set angle/deflect/Eb ranges in Measurement "
                    f"Manager first."
                )
            method = (
                bm.interp_method
                if bm.interp_method in ("linear", "nearest", "cubic")
                else "linear"
            )
            I_exp_meas = regrid_to_measurement_grid(
                m, I_exp_src, src_kx=Kx_src, src_ky=Ky_src, src_eb=Eb_src,
                method=method, value_kind="intensity",
            )  # shape: (Nx_meas, Ny_meas, NEb_meas)
            if orb_vec_src is not None:
                orb_vec_meas = regrid_to_measurement_grid(
                    m, orb_vec_src, src_kx=Kx_src, src_ky=Ky_src, src_eb=Eb_src,
                    method=method, value_kind="orbital_vec",
                )  # shape: (Nx_meas, Ny_meas, NEb_meas, O)
            else:
                orb_vec_meas = None
            # The Kx/Ky/Eb we feed the engine are the Measurement's
            # grid (1-D axes), not the source mesh's axes.
            Kx_ax = grid["kx"]
            Ky_ax = grid["ky"]
            Eb_ax = grid["eb"]
            # If the user provided a custom basis, hand it through to the
            # engine by remapping DEFAULT_BASIS labels where possible.
            # (The engine takes (n,l,m) tuples; if the labels don't carry
            # (n,l,m) info, we keep DEFAULT_BASIS as a safe fallback.)
            custom_basis = self._basis_labels_to_tuples(basis_labels)
            basis_for_engine = custom_basis if custom_basis is not None else DEFAULT_BASIS
        else:
            # --- Source 2: legacy kxky_energy external_params ---
            # The legacy path is a flat (N, 4) point list, not a
            # structured 3-D grid, so the regrid concept does not
            # apply. The fitter consumes each row as an independent
            # K point. (This path is being phased out in favour of
            # the bound-mesh path above.)
            ext = m.external_params
            if ext.data_mode != "kxky_energy" or not ext.kxkyeb_file:
                raise ValueError(
                    f"Measurement #{m.id} ({m.name}) has no usable intensity source.\n"
                    f"Either:\n"
                    f"  (a) click 'Bind Mesh...' in the Measurement Manager and\n"
                    f"      bind (Kx, Ky, Eb, Intensity) mesh files, OR\n"
                    f"  (b) load it in the External File Generator and click\n"
                    f"      'Send to Measurement' to populate kxky_energy data."
                )
            if not ext.has_intensity:
                raise ValueError(
                    f"Measurement #{m.id} ({m.name}) has no intensity column. "
                    f"Re-export with has_intensity=True, or bind a mesh."
                )
            # Load the KxKyEb data
            if ext.kxkyeb_format == "npy":
                data = np.load(ext.kxkyeb_file)
            elif ext.kxkyeb_format == "csv":
                data = np.loadtxt(ext.kxkyeb_file, delimiter=",")
            else:
                data = np.loadtxt(ext.kxkyeb_file)
            Kx_ax = data[:, 0]
            Ky_ax = data[:, 1]
            Eb_ax = data[:, 2]
            I_exp_meas = data[:, 3]   # 1-D, will be used as-is
            orb_vec_meas = None
            basis_for_engine = DEFAULT_BASIS

        # Compute Kz from energy conservation.
        lp = m.light_params
        pp = m.params
        kmag_factor = 0.5123167183023806
        if grid is not None:
            # Bound path: structured 3-D Kz on the Measurement's grid.
            KX, KY, EB = np.meshgrid(Kx_ax, Ky_ax, Eb_ax, indexing="ij")
            Ekin = lp.hv - pp.work_func - EB
            K_sq = (kmag_factor ** 2) * np.maximum(Ekin, 0.0)
            Kz_3d = np.sqrt(np.maximum(0.0, K_sq - KX ** 2 - KY ** 2))
            # Flatten to 1-D for the FittingEngine.
            Kx_flat = KX.ravel()
            Ky_flat = KY.ravel()
            Kz_flat = Kz_3d.ravel()
            I_exp_flat = np.asarray(I_exp_meas).ravel()
            # Cache the (Nx, Ny, NEb) shape for any later consumer
            # (e.g. plotting, exporting).
            self._fitted_shape = (
                len(Kx_ax), len(Ky_ax), len(Eb_ax),
            )
        else:
            # Legacy path: flat 1-D Kz.
            Ekin = lp.hv - pp.work_func - Eb_ax
            K_sq = (kmag_factor ** 2) * np.maximum(Ekin, 0.0)
            Kz_sq = np.maximum(0.0, K_sq - Kx_ax ** 2 - Ky_ax ** 2)
            Kz_flat = np.sqrt(Kz_sq)
            Kx_flat = np.asarray(Kx_ax, dtype=float)
            Ky_flat = np.asarray(Ky_ax, dtype=float)
            I_exp_flat = np.asarray(I_exp_meas, dtype=float)
            self._fitted_shape = None

        # Construct the optimizer class
        opt_name = self.optimizer_var.get()
        OptCls = OPTIMIZER_REGISTRY[opt_name]

        # Build the engine
        engine = OptCls(
            kx=Kx_flat, ky=Ky_flat, kz=Kz_flat, intensity_exp=I_exp_flat,
            basis=basis_for_engine,
            light_polType=lp.light_polType,
            light_azimuth=lp.light_azimuth,
            light_elevation=lp.light_elevation,
            light_roll=lp.light_roll,
            Pol_Chi=lp.Pol_Chi, Pol_delta=lp.Pol_delta,
            omega=lp.omega, theta=lp.theta, phi=lp.phi,
            slit=lp.slit, work_func=pp.work_func,
            slitAcceptedAngle=pp.slit_angle,
            A_const=self.A_const_var.get(),
            lambda_smooth=self.lambda_var.get(),
            n_neighbors=4, verbose=False,
        )

        # Build initial weights
        init_source = self.init_source_var.get()
        if init_source == "uniform":
            w0 = engine.initial_weights("uniform")
        elif init_source == "vasp":
            pband_file = self.pband_path_var.get()
            if not pband_file or not os.path.exists(pband_file):
                raise ValueError("VASP PBAND file not selected or missing.")
            w0 = engine.initial_weights_from_vasp(pband_file, self.vasp_atom_n_var.get())
        elif init_source == "efg":
            efg_file = self.efg_path_var.get()
            if not efg_file or not os.path.exists(efg_file):
                raise ValueError("EFG file not selected or missing.")
            w0 = engine.initial_weights_from_efg(efg_file)
        elif init_source == "bound":
            # Reuse the orbital_vec that was already regridded to
            # the Measurement's grid above (in Source 1). Falls
            # back to uniform when no bound mesh / no orbital vec
            # was supplied.
            if orb_vec_meas is not None:
                # orb_vec_meas has shape (Nx, Ny, NEb, O) on the
                # Measurement's grid. Flatten to (N, O) to match
                # the engine's flat (N_points, n_orbitals) layout.
                w0 = engine.initial_weights_from_bound(
                    np.asarray(orb_vec_meas).reshape(-1, orb_vec_meas.shape[-1])
                )
            else:
                w0 = engine.initial_weights("uniform")
        else:
            w0 = engine.initial_weights("uniform")

        self.current_engine = engine
        return engine, w0

    # ------------------------------------------------------------------
    # Run / stop fitting
    # ------------------------------------------------------------------
    def _run_fitting(self) -> None:
        try:
            engine, w0 = self._build_engine()
        except Exception as e:
            messagebox.showerror("Setup error", str(e))
            return

        # If L-curve mode, do the scan first
        if self.lambda_mode_var.get() == "lcurve":
            self._run_lcurve(engine, w0)
            return

        # Otherwise run a single fit on a background thread
        self._stop_requested = False
        self.run_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal")
        self.export_btn.configure(state="disabled")
        self.progress_var.set(0)
        self.progress_label.configure(text="Running…")

        opt_name = self.optimizer_var.get()
        max_iter = int(self.max_iter_var.get())
        lr = float(self.lr_var.get())

        history_holder: List[List[float]] = [[]]

        def progress_cb(loss, logits, it):
            history_holder[0].append(loss)
            # Update UI on main thread
            self.parent.after(0, lambda: self._update_progress(loss, it, max_iter, history_holder[0]))

        def runner():
            try:
                if opt_name == "Adam":
                    res = engine.fit(w0, max_iter=max_iter, lr=lr, grad_clip=1.0,
                                     log_every=max(1, max_iter // 50), callback=progress_cb)
                elif opt_name == "SGD":
                    res = engine.fit(w0, max_iter=max_iter, lr=lr, momentum=0.9, grad_clip=1.0,
                                     log_every=max(1, max_iter // 50), callback=progress_cb)
                elif opt_name == "L-BFGS":
                    res = engine.fit(w0, max_iter=max_iter, ftol=1e-10, gtol=1e-7,
                                     log_every=max(1, max_iter // 50), callback=progress_cb)
                else:  # LM
                    res = engine.fit(w0, max_iter=max_iter, ftol=1e-10, xtol=1e-10, gtol=1e-10,
                                     log_every=max(1, max_iter // 50), callback=progress_cb)
                self.parent.after(0, lambda: self._on_finish(res))
            except Exception as e:
                self.parent.after(0, lambda exc=e: self._on_error(exc))

        self._fit_thread = threading.Thread(target=runner, daemon=True)
        self._fit_thread.start()

    def _stop_fitting(self) -> None:
        self._stop_requested = True
        self.progress_label.configure(text="Stopping…")

    def _update_progress(self, loss, it, max_iter, history) -> None:
        if self._stop_requested:
            return
        self.progress_var.set(min(1.0, it / max_iter))
        self.progress_label.configure(text=f"iter {it}/{max_iter}  loss={loss:.4e}")
        if history:
            self._plot_loss(history)

    def _on_finish(self, res: Dict[str, Any]) -> None:
        self.last_result = res
        self.progress_var.set(1.0)
        self.progress_label.configure(text=f"Done. final loss = {res['loss']:.4e}")
        self.run_btn.configure(state="normal")
        self.stop_btn.configure(state="disabled")
        self.export_btn.configure(state="normal")
        self._plot_loss(res["history"])
        self._plot_fit_vs_exp(res)
        self._plot_w_heatmap(res)

    def _on_error(self, exc: Exception) -> None:
        messagebox.showerror("Fitting error", str(exc))
        self.progress_label.configure(text=f"Error: {exc}")
        self.run_btn.configure(state="normal")
        self.stop_btn.configure(state="disabled")

    # ------------------------------------------------------------------
    # L-curve
    # ------------------------------------------------------------------
    def _run_lcurve(self, engine: FittingEngine, w0: np.ndarray) -> None:
        """Run L-curve scan, pick λ at the corner, refit at that λ."""
        from scipy.optimize import minimize
        self.progress_label.configure(text="L-curve scan…")
        self.parent.update_idletasks()

        lambdas = [0.0, 1e-5, 1e-4, 1e-3, 1e-2, 1e-1, 1.0]
        data_losses, smooth_losses = [], []
        for lam in lambdas:
            engine.lambda_smooth = lam
            res = engine.fit(w0, max_iter=200, ftol=1e-10, gtol=1e-7)
            I_sim = engine.predict_intensity(res["logits"])
            data_losses.append(float(np.mean((I_sim - engine.intensity_exp) ** 2)))
            diff = res["weights"][:, None, :] - res["weights"][engine.neighbor_idx]
            smooth_losses.append(float(np.mean(np.sum(diff ** 2, axis=-1))))

        # Pick the corner of the L-curve (max curvature in log-log space)
        log_d = np.log10(np.array(data_losses) + 1e-30)
        log_s = np.log10(np.array(smooth_losses) + 1e-30)
        # Discrete curvature: |x'|y'' - y'|x''| / (x'^2 + y'^2)^1.5
        best_idx = 0
        best_curv = -1
        for i in range(1, len(lambdas) - 1):
            xp = log_d[i + 1] - log_d[i - 1]
            yp = log_s[i + 1] - log_s[i - 1]
            xpp = log_d[i + 1] - 2 * log_d[i] + log_d[i - 1]
            ypp = log_s[i + 1] - 2 * log_s[i] + log_s[i - 1]
            curv = abs(xp * ypp - yp * xpp) / (xp ** 2 + yp ** 2) ** 1.5
            if curv > best_curv:
                best_curv = curv
                best_idx = i
        chosen_lambda = lambdas[best_idx]
        self.progress_label.configure(text=f"L-curve: best λ = {chosen_lambda:.1e}")
        self.lambda_var.set(chosen_lambda)

        # Refit at chosen λ
        engine.lambda_smooth = chosen_lambda
        res = engine.fit(w0, max_iter=int(self.max_iter_var.get()),
                         ftol=1e-12, gtol=1e-8)
        self._on_finish(res)

    # ------------------------------------------------------------------
    # Plots
    # ------------------------------------------------------------------
    def _plot_loss(self, history: List[float]) -> None:
        self.loss_ax.clear()
        if not history:
            return
        self.loss_ax.plot(history, "b-", linewidth=1)
        self.loss_ax.set_yscale("log")
        self.loss_ax.set_xlabel("iteration")
        self.loss_ax.set_ylabel("loss (log)")
        self.loss_ax.set_title("Optimization history")
        self.loss_ax.grid(True, alpha=0.3)
        self.loss_fig.tight_layout()
        self.loss_canvas.draw_idle()

    def _plot_fit_vs_exp(self, res: Dict[str, Any]) -> None:
        engine = self.current_engine
        I_sim = engine.predict_intensity(res["logits"])
        self.fit_ax.clear()
        self.fit_ax.scatter(engine.intensity_exp, I_sim, s=15, alpha=0.7, c="blue")
        lo = float(min(engine.intensity_exp.min(), I_sim.min()))
        hi = float(max(engine.intensity_exp.max(), I_sim.max()))
        self.fit_ax.plot([lo, hi], [lo, hi], "r--", linewidth=1, label="y = x")
        self.fit_ax.set_xlabel("I_exp")
        self.fit_ax.set_ylabel("I_fit")
        self.fit_ax.set_title("I_exp vs I_fit (perfect fit = y=x line)")
        self.fit_ax.legend()
        self.fit_ax.grid(True, alpha=0.3)
        self.fit_fig.tight_layout()
        self.fit_canvas.draw_idle()

    def _plot_w_heatmap(self, res: Dict[str, Any]) -> None:
        w = res["weights"]  # (N, O)
        engine = self.current_engine
        n = w.shape[0]
        side = int(np.sqrt(n))
        if side * side != n:
            self.w_ax.clear()
            self.w_ax.text(0.5, 0.5, "Non-square K grid; w(k) shown as (N x 9)",
                           ha="center", va="center", transform=self.w_ax.transAxes)
            self.w_canvas.draw_idle()
            return
        w_grid = w.reshape(side, side, 9)
        # Show the most-dominant orbital at each (i,j)
        idx = np.argmax(w_grid, axis=-1)
        self.w_ax.clear()
        im = self.w_ax.imshow(idx, origin="lower", cmap="tab10", vmin=0, vmax=8)
        self.w_ax.set_title("Dominant orbital index per K point")
        self.w_ax.set_xlabel("kx index")
        self.w_ax.set_ylabel("ky index")
        self.w_fig.tight_layout()
        self.w_canvas.draw_idle()

    # ------------------------------------------------------------------
    # Export
    # ------------------------------------------------------------------
    def _export_results(self) -> None:
        if not self.last_result or not self.current_engine:
            messagebox.showinfo("Nothing to export", "Run a fit first.")
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".npz",
            filetypes=[("NumPy archive", "*.npz"), ("CSV", "*.csv"), ("All", "*.*")],
            title="Save fitting result",
        )
        if not path:
            return
        engine = self.current_engine
        I_sim = engine.predict_intensity(self.last_result["logits"])
        w = self.last_result["weights"]
        meta = {
            "kpoints": engine.kpoints,
            "intensity_exp": engine.intensity_exp,
            "intensity_sim": I_sim,
            "weights": w,
            "logits": self.last_result["logits"],
            "A_const": engine.A_const,
            "lambda_smooth": engine.lambda_smooth,
            "basis": np.array([f"{n}{_lm_label(l, m)}" for n, l, m in engine.basis]),
            "optimizer": self.optimizer_var.get(),
            "measurement_id": self.selected_id,
        }
        if path.endswith(".csv"):
            with open(path, "w", encoding="utf-8") as f:
                f.write("# Clotho Fitting Result\n")
                for k, v in meta.items():
                    if isinstance(v, np.ndarray):
                        f.write(f"# {k}: shape={v.shape}\n")
                    else:
                        f.write(f"# {k}={v}\n")
                f.write("# kx,ky,kz,I_exp,I_sim,weights[0..8]\n")
                rows = np.concatenate(
                    [engine.kpoints, engine.intensity_exp[:, None], I_sim[:, None], w], axis=1
                )
                np.savetxt(f, rows, delimiter=",", fmt="%.6e")
        else:
            np.savez(path, **meta)
        self.progress_label.configure(text=f"Saved → {path}")


def _lm_label(l: int, m: int) -> str:
    """Render (l, m) as a short orbital label (e.g., 'pz', 'dx2y2')."""
    if l == 0:
        return "s"
    if l == 1:
        return {0: "pz", 1: "px", -1: "py"}[m]
    if l == 2:
        return {-2: "dxy", -1: "dyz", 0: "dz2", 1: "dxz", 2: "dx2y2"}[m]
    return f"l{l}m{m}"

# ============================================================================
# 25/32  clotho_gui/module_guis/tb_gui.py
# ============================================================================

"""
TB -> A(k, Eb) builder GUI for Clotho.

Wraps the four pure-Python modules
    - clotho_gui.module_guis.tight_binding
    - clotho_gui.module_guis.self_energy
    - clotho_gui.module_guis.tb_spectral
    - clotho_gui.module_guis.intensity          (optional, for I preview)

into a single Toplevel panel.  The user can:

  1. Build a crystal  (atoms, lattice vectors, valence orbitals).
  2. Tune the hopping (cutoff factor, decay length, per-pair overrides).
  3. Choose a self-energy Sigma form and set its free parameters.
  4. Define a (Kx, Ky, Eb) grid and pick a band index.
  5. Run the forward pipeline to obtain A(k, Eb).
  6. Inspect three diagnostic plots and export the result to
     data/A_cache/ in the Clotho-compatible format.

The example preset in section 1 is the canonical graphene pz
honeycomb from the docs; pressing "Load example" populates all
five sections so the user can run a complete workflow in three clicks.
"""

import os
import sys
from typing import List, Optional, Tuple

import numpy as np

# Make sure the repo root is importable so the module can be launched
# both as ``python -m clotho_gui.tb_gui`` and as part of main_gui.

import tkinter as tk
from tkinter import ttk, filedialog, messagebox

import customtkinter as ctk

import matplotlib
matplotlib.use("Agg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from clotho_gui.module_guis.base_module import BaseModuleGUI
from clotho_gui.module_guis.tight_binding import (
    Atom,
    Lattice,
    HoppingParams,
    TBCrystal,
    get_atomic_diameter,
    get_default_orbitals,
    auto_r_reference,
)
from clotho_gui.module_guis.self_energy import (
    SELF_ENERGY_FORMS,
    list_self_energy_forms,
    get_self_energy_form,
)
from clotho_gui.module_guis.tb_spectral import (
    compute_A_from_TB,
    build_metadata,
    write_A,
    write_A_metadata,
    a_npz_path_for,
    a_json_path_for,
)


# ---------------------------------------------------------------------------
# Presets (so the user can run a complete workflow in three clicks)
# ---------------------------------------------------------------------------
PRESETS: dict = {
    "graphene_pz": {
        "lattice": lambda: Lattice(a1=(2.46, 0.0, 0.0),
                                   a2=(2.46 / 2, 2.46 * np.sqrt(3) / 2, 0.0)),
        "atoms": lambda: [
            Atom("C", (0.0, 0.0, 0.0), orbitals=["pz"]),
            Atom("C", (2.46 / 2, 2.46 / (2 * np.sqrt(3)), 0.0), orbitals=["pz"]),
        ],
        "hopping": lambda: HoppingParams(
            cutoff_factor=1.5, decay_length=0.5,
            t0={"pz+pz": -2.7},
            r_ref={"C+C": 2.46 / np.sqrt(3)},
        ),
        "sigma_form": "constant_im",
        "sigma_params": [0.2],
        "k_range": (-3.2, 3.2),
        "eb_range": (-8.0, 4.0),
        "n_kx": 31, "n_ky": 31, "n_eb": 51,
        "band_index": 0,
    },
    "h_chain_s": {
        "lattice": lambda: Lattice(a1=(2.0, 0.0, 0.0)),
        "atoms": lambda: [
            Atom("H", (0.0, 0.0, 0.0), orbitals=["s"]),
            Atom("H", (1.0, 0.0, 0.0), orbitals=["s"]),
        ],
        "hopping": lambda: HoppingParams(
            cutoff_factor=1.5, decay_length=0.5,
            t0={"s+s": -1.0},
            r_ref={"H+H": 1.0},
        ),
        "sigma_form": "constant_im",
        "sigma_params": [0.1],
        "k_range": (-3.2, 3.2),
        "eb_range": (-10.0, 1.0),
        "n_kx": 41, "n_ky": 1, "n_eb": 51,
        "band_index": 0,
    },
    "cu_dxy_2d": {
        "lattice": lambda: Lattice(a1=(2.56, 0.0, 0.0), a2=(0.0, 2.56, 0.0)),
        "atoms": lambda: [Atom("Cu", (0.0, 0.0, 0.0), orbitals=["dxy"])],
        "hopping": lambda: HoppingParams(
            cutoff_factor=1.5, decay_length=0.5,
            t0={"dxy+dxy": -0.8},
            r_ref={"Cu+Cu": 2.56},
        ),
        "sigma_form": "fermi_liquid",
        "sigma_params": [0.0, 0.1, 0.0],
        "k_range": (-3.2, 3.2),
        "eb_range": (-5.0, 5.0),
        "n_kx": 31, "n_ky": 31, "n_eb": 51,
        "band_index": 0,
    },
}


# ---------------------------------------------------------------------------
# Module
# ---------------------------------------------------------------------------
class TBBuilderModule(BaseModuleGUI):
    """Top-level GUI for the TB -> A(k, Eb) forward pipeline."""

    def __init__(self, parent, main_gui=None):
        super().__init__(parent, main_gui)
        self.parent.title("TB Builder  ->  A(k, Eb)")
        self.parent.geometry("1180x900")

        # ---------- in-memory state ----------
        self.atoms: List[Atom] = []          # mirrors the Treeview
        self.lattice_a1 = np.array([2.46, 0.0, 0.0])
        self.lattice_a2 = np.array([2.46 / 2, 2.46 * np.sqrt(3) / 2, 0.0])
        self.lattice_a3 = np.array([0.0, 0.0, 0.0])

        self.cutoff_factor = tk.DoubleVar(value=1.5)
        self.decay_length = tk.DoubleVar(value=0.5)
        self.t0_overrides_str = tk.StringVar(value="pz+pz: -2.7")
        self.r_ref_overrides_str = tk.StringVar(value="C+C: 1.42")

        self.sigma_form_var = tk.StringVar(value="constant_im")
        self.sigma_param_vars: List[tk.StringVar] = []  # rebuilt on form change

        self.n_kx = tk.IntVar(value=31)
        self.n_ky = tk.IntVar(value=31)
        self.n_eb = tk.IntVar(value=51)
        self.kx_min = tk.DoubleVar(value=-3.2)
        self.kx_max = tk.DoubleVar(value=3.2)
        self.ky_min = tk.DoubleVar(value=-3.2)
        self.ky_max = tk.DoubleVar(value=3.2)
        self.eb_min = tk.DoubleVar(value=-8.0)
        self.eb_max = tk.DoubleVar(value=4.0)
        self.band_index = tk.IntVar(value=0)
        self.tag = tk.StringVar(value="my_crystal")

        # ---------- results cache ----------
        self.A = None
        self.kx = None
        self.ky = None
        self.eb = None
        self.bands = None        # (n_bands, n_kx, n_ky) from band_structure
        self.last_crystal: Optional[TBCrystal] = None
        self.last_npz_path: Optional[str] = None

        # ---------- start with the graphene preset (deferred until widgets exist) ----------
        self.create_widgets()
        self._load_preset("graphene_pz")
        self.on_open()

    # =====================================================================
    # Widgets
    # =====================================================================
    def create_widgets(self) -> None:
        self.parent.rowconfigure(0, weight=1)
        self.parent.columnconfigure(0, weight=1)

        # Scrollable root so the panel can grow vertically
        outer = ctk.CTkFrame(self.parent)
        outer.grid(row=0, column=0, sticky="nsew")
        outer.rowconfigure(0, weight=1)
        outer.columnconfigure(0, weight=1)

        self.scroll = ctk.CTkScrollableFrame(outer, width=1140, height=860)
        self.scroll.grid(row=0, column=0, sticky="nsew", padx=4, pady=4)
        self.scroll.columnconfigure(0, weight=1)

        # Title
        ctk.CTkLabel(
            self.scroll, text="TB  ->  A(k, Eb)  Forward Pipeline",
            font=ctk.CTkFont(size=18, weight="bold"),
        ).grid(row=0, column=0, padx=8, pady=(8, 4), sticky="w")

        # Preset chooser
        preset_row = ctk.CTkFrame(self.scroll)
        preset_row.grid(row=1, column=0, padx=8, pady=4, sticky="ew")
        ctk.CTkLabel(preset_row, text="Preset:").pack(side="left", padx=4)
        self.preset_menu = ctk.CTkOptionMenu(
            preset_row,
            values=list(PRESETS.keys()),
            command=self._load_preset,
        )
        self.preset_menu.pack(side="left", padx=4)
        ctk.CTkButton(
            preset_row, text="Load example (graphene)",
            command=lambda: self._load_preset("graphene_pz"),
        ).pack(side="left", padx=4)

        # --- Section 1: Crystal & Lattice ---
        self._build_crystal_section(row=2)

        # --- Section 2: Hopping ---
        self._build_hopping_section(row=3)

        # --- Section 3: Self-energy ---
        self._build_self_energy_section(row=4)

        # --- Section 4: K / Eb grid + run ---
        self._build_run_section(row=5)

        # --- Section 5: Results ---
        self._build_results_section(row=6)

        # Build initial sigma param editor
        self._rebuild_sigma_param_editor()

    # -------------------------------------------------------------------
    # Section 1 — Crystal & Lattice
    # -------------------------------------------------------------------
    def _build_crystal_section(self, row: int) -> None:
        sec = ctk.CTkFrame(self.scroll)
        sec.grid(row=row, column=0, padx=8, pady=4, sticky="ew")
        sec.columnconfigure(1, weight=1)
        ctk.CTkLabel(
            sec, text="1. Crystal & Lattice",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).grid(row=0, column=0, columnspan=4, padx=6, pady=4, sticky="w")

        # Lattice vectors
        ctk.CTkLabel(sec, text="a1 (x,y,z)").grid(row=1, column=0, padx=4, pady=2, sticky="w")
        self.a1_entry = ctk.CTkEntry(sec, width=240)
        self.a1_entry.insert(0, f"{self.lattice_a1[0]:.4f}, {self.lattice_a1[1]:.4f}, {self.lattice_a1[2]:.4f}")
        self.a1_entry.grid(row=1, column=1, columnspan=3, padx=4, pady=2, sticky="ew")

        ctk.CTkLabel(sec, text="a2 (x,y,z)").grid(row=2, column=0, padx=4, pady=2, sticky="w")
        self.a2_entry = ctk.CTkEntry(sec, width=240)
        self.a2_entry.insert(0, f"{self.lattice_a2[0]:.4f}, {self.lattice_a2[1]:.4f}, {self.lattice_a2[2]:.4f}")
        self.a2_entry.grid(row=2, column=1, columnspan=3, padx=4, pady=2, sticky="ew")

        ctk.CTkLabel(sec, text="a3 (x,y,z)").grid(row=3, column=0, padx=4, pady=2, sticky="w")
        self.a3_entry = ctk.CTkEntry(sec, width=240)
        self.a3_entry.insert(0, f"{self.lattice_a3[0]:.4f}, {self.lattice_a3[1]:.4f}, {self.lattice_a3[2]:.4f}")
        self.a3_entry.grid(row=3, column=1, columnspan=3, padx=4, pady=2, sticky="ew")

        # Atom table
        atom_frame = ctk.CTkFrame(sec)
        atom_frame.grid(row=4, column=0, columnspan=4, padx=4, pady=6, sticky="nsew")
        atom_frame.columnconfigure(0, weight=1)

        ctk.CTkLabel(atom_frame, text="Atoms (element, position, orbitals):").grid(
            row=0, column=0, columnspan=2, padx=4, pady=2, sticky="w"
        )

        # Treeview (tkinter, not customtkinter, for the standard look)
        tree_frame = tk.Frame(atom_frame)
        tree_frame.grid(row=1, column=0, columnspan=2, padx=4, pady=2, sticky="nsew")
        atom_frame.rowconfigure(1, weight=1)
        atom_frame.columnconfigure(0, weight=1)

        cols = ("element", "x", "y", "z", "orbitals")
        self.atom_tree = ttk.Treeview(tree_frame, columns=cols, show="headings", height=5)
        for col, w in zip(cols, (60, 70, 70, 70, 240)):
            self.atom_tree.heading(col, text=col)
            self.atom_tree.column(col, width=w, anchor="w")
        self.atom_tree.pack(side="left", fill="both", expand=True)
        atom_sb = ttk.Scrollbar(tree_frame, orient="vertical", command=self.atom_tree.yview)
        atom_sb.pack(side="right", fill="y")
        self.atom_tree.configure(yscrollcommand=atom_sb.set)

        # Atom editor
        editor = ctk.CTkFrame(atom_frame)
        editor.grid(row=2, column=0, columnspan=2, padx=4, pady=4, sticky="ew")
        editor.columnconfigure(1, weight=1)
        ctk.CTkLabel(editor, text="Element").grid(row=0, column=0, padx=2, pady=2, sticky="w")
        self.atom_element = ctk.CTkEntry(editor, width=80)
        self.atom_element.grid(row=0, column=1, padx=2, pady=2, sticky="w")
        ctk.CTkLabel(editor, text="Position (x,y,z)").grid(row=0, column=2, padx=2, pady=2, sticky="w")
        self.atom_pos = ctk.CTkEntry(editor, width=200)
        self.atom_pos.grid(row=0, column=3, padx=2, pady=2, sticky="w")
        ctk.CTkLabel(editor, text="Orbitals (csv)").grid(row=0, column=4, padx=2, pady=2, sticky="w")
        self.atom_orb = ctk.CTkEntry(editor, width=200)
        self.atom_orb.grid(row=0, column=5, padx=2, pady=2, sticky="w")

        ctk.CTkButton(editor, text="Add / Update", command=self._add_or_update_atom).grid(
            row=0, column=6, padx=4, pady=2
        )
        ctk.CTkButton(editor, text="Remove", command=self._remove_atom).grid(
            row=0, column=7, padx=4, pady=2
        )
        self.atom_tree.bind("<<TreeviewSelect>>", self._on_atom_select)

    # -------------------------------------------------------------------
    # Section 2 — Hopping
    # -------------------------------------------------------------------
    def _build_hopping_section(self, row: int) -> None:
        sec = ctk.CTkFrame(self.scroll)
        sec.grid(row=row, column=0, padx=8, pady=4, sticky="ew")
        sec.columnconfigure(1, weight=1)
        ctk.CTkLabel(
            sec, text="2. Hopping parameters",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).grid(row=0, column=0, columnspan=4, padx=6, pady=4, sticky="w")

        ctk.CTkLabel(sec, text="cutoff_factor").grid(row=1, column=0, padx=4, pady=2, sticky="w")
        ctk.CTkEntry(sec, textvariable=self.cutoff_factor, width=80).grid(
            row=1, column=1, padx=4, pady=2, sticky="w"
        )
        ctk.CTkLabel(sec, text="decay_length (A)").grid(row=1, column=2, padx=4, pady=2, sticky="w")
        ctk.CTkEntry(sec, textvariable=self.decay_length, width=80).grid(
            row=1, column=3, padx=4, pady=2, sticky="w"
        )

        ctk.CTkLabel(sec, text="t0 overrides (key: value, ...)").grid(
            row=2, column=0, padx=4, pady=2, sticky="w"
        )
        ctk.CTkEntry(sec, textvariable=self.t0_overrides_str, width=300).grid(
            row=2, column=1, columnspan=3, padx=4, pady=2, sticky="ew"
        )

        ctk.CTkLabel(sec, text="r_ref overrides (key: value, ...)").grid(
            row=3, column=0, padx=4, pady=2, sticky="w"
        )
        ctk.CTkEntry(sec, textvariable=self.r_ref_overrides_str, width=300).grid(
            row=3, column=1, columnspan=3, padx=4, pady=2, sticky="ew"
        )

        ctk.CTkLabel(
            sec, text="(atoms → nearest-neighbor distance auto-detected for missing r_ref)",
            text_color="gray",
        ).grid(row=4, column=0, columnspan=4, padx=4, pady=(2, 4), sticky="w")

    # -------------------------------------------------------------------
    # Section 3 — Self-energy
    # -------------------------------------------------------------------
    def _build_self_energy_section(self, row: int) -> None:
        sec = ctk.CTkFrame(self.scroll)
        sec.grid(row=row, column=0, padx=8, pady=4, sticky="ew")
        sec.columnconfigure(1, weight=1)
        ctk.CTkLabel(
            sec, text="3. Self-energy  Sigma(k, Eb)",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).grid(row=0, column=0, columnspan=2, padx=6, pady=4, sticky="w")

        ctk.CTkLabel(sec, text="Form:").grid(row=1, column=0, padx=4, pady=2, sticky="w")
        self.sigma_menu = ctk.CTkOptionMenu(
            sec,
            values=list_self_energy_forms(),
            variable=self.sigma_form_var,
            command=lambda _v: self._rebuild_sigma_param_editor(),
        )
        self.sigma_menu.grid(row=1, column=1, padx=4, pady=2, sticky="w")

        # Container that holds one row of (label, entry) per Sigma param
        self.sigma_param_frame = ctk.CTkFrame(sec)
        self.sigma_param_frame.grid(row=2, column=0, columnspan=2, padx=4, pady=4, sticky="ew")
        self.sigma_param_frame.columnconfigure(1, weight=1)

        ctk.CTkLabel(
            self.sigma_param_frame, text="(parameters below are evaluated by the chosen form)",
            text_color="gray",
        ).grid(row=99, column=0, columnspan=2, padx=4, pady=2, sticky="w")

    def _rebuild_sigma_param_editor(self) -> None:
        for child in self.sigma_param_frame.winfo_children():
            child.destroy()
        form_name = self.sigma_form_var.get()
        form = SELF_ENERGY_FORMS[form_name]
        self.sigma_param_vars = []
        for i, name in enumerate(form.param_names):
            ctk.CTkLabel(self.sigma_param_frame, text=f"  {name}").grid(
                row=i, column=0, padx=4, pady=2, sticky="w"
            )
            var = tk.StringVar(value="0.0")
            self.sigma_param_vars.append(var)
            ctk.CTkEntry(self.sigma_param_frame, textvariable=var, width=120).grid(
                row=i, column=1, padx=4, pady=2, sticky="w"
            )
        if not form.param_names:
            ctk.CTkLabel(
                self.sigma_param_frame, text="  (no free parameters)",
                text_color="gray",
            ).grid(row=0, column=0, columnspan=2, padx=4, pady=2, sticky="w")
        # Re-anchor the trailing hint
        ctk.CTkLabel(
            self.sigma_param_frame, text="(parameters evaluated by the chosen form)",
            text_color="gray",
        ).grid(row=99, column=0, columnspan=2, padx=4, pady=2, sticky="w")

    # -------------------------------------------------------------------
    # Section 4 — K / Eb grid + run
    # -------------------------------------------------------------------
    def _build_run_section(self, row: int) -> None:
        sec = ctk.CTkFrame(self.scroll)
        sec.grid(row=row, column=0, padx=8, pady=4, sticky="ew")
        sec.columnconfigure(7, weight=1)
        ctk.CTkLabel(
            sec, text="4. Grid  &  Run",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).grid(row=0, column=0, columnspan=8, padx=6, pady=4, sticky="w")

        # K grid
        ctk.CTkLabel(sec, text="n_kx").grid(row=1, column=0, padx=4, pady=2, sticky="w")
        ctk.CTkEntry(sec, textvariable=self.n_kx, width=60).grid(row=1, column=1, padx=4, pady=2, sticky="w")
        ctk.CTkLabel(sec, text="kx_min").grid(row=1, column=2, padx=4, pady=2, sticky="w")
        ctk.CTkEntry(sec, textvariable=self.kx_min, width=80).grid(row=1, column=3, padx=4, pady=2, sticky="w")
        ctk.CTkLabel(sec, text="kx_max").grid(row=1, column=4, padx=4, pady=2, sticky="w")
        ctk.CTkEntry(sec, textvariable=self.kx_max, width=80).grid(row=1, column=5, padx=4, pady=2, sticky="w")

        ctk.CTkLabel(sec, text="n_ky").grid(row=2, column=0, padx=4, pady=2, sticky="w")
        ctk.CTkEntry(sec, textvariable=self.n_ky, width=60).grid(row=2, column=1, padx=4, pady=2, sticky="w")
        ctk.CTkLabel(sec, text="ky_min").grid(row=2, column=2, padx=4, pady=2, sticky="w")
        ctk.CTkEntry(sec, textvariable=self.ky_min, width=80).grid(row=2, column=3, padx=4, pady=2, sticky="w")
        ctk.CTkLabel(sec, text="ky_max").grid(row=2, column=4, padx=4, pady=2, sticky="w")
        ctk.CTkEntry(sec, textvariable=self.ky_max, width=80).grid(row=2, column=5, padx=4, pady=2, sticky="w")

        # Eb grid
        ctk.CTkLabel(sec, text="n_eb").grid(row=3, column=0, padx=4, pady=2, sticky="w")
        ctk.CTkEntry(sec, textvariable=self.n_eb, width=60).grid(row=3, column=1, padx=4, pady=2, sticky="w")
        ctk.CTkLabel(sec, text="eb_min").grid(row=3, column=2, padx=4, pady=2, sticky="w")
        ctk.CTkEntry(sec, textvariable=self.eb_min, width=80).grid(row=3, column=3, padx=4, pady=2, sticky="w")
        ctk.CTkLabel(sec, text="eb_max").grid(row=3, column=4, padx=4, pady=2, sticky="w")
        ctk.CTkEntry(sec, textvariable=self.eb_max, width=80).grid(row=3, column=5, padx=4, pady=2, sticky="w")

        # band index + tag
        ctk.CTkLabel(sec, text="band_index").grid(row=4, column=0, padx=4, pady=2, sticky="w")
        ctk.CTkEntry(sec, textvariable=self.band_index, width=60).grid(row=4, column=1, padx=4, pady=2, sticky="w")
        ctk.CTkLabel(sec, text="export tag").grid(row=4, column=2, padx=4, pady=2, sticky="w")
        ctk.CTkEntry(sec, textvariable=self.tag, width=160).grid(row=4, column=3, columnspan=2, padx=4, pady=2, sticky="w")

        # Run / export buttons
        ctk.CTkButton(
            sec, text="Run TB  ->  A(k, Eb)",
            command=self._run_pipeline,
            fg_color="#1f6aa5",
        ).grid(row=5, column=0, columnspan=3, padx=4, pady=8, sticky="ew")
        ctk.CTkButton(
            sec, text="Export A.npz / A.json",
            command=self._export_A,
        ).grid(row=5, column=3, columnspan=3, padx=4, pady=8, sticky="ew")

    # -------------------------------------------------------------------
    # Section 5 — Results
    # -------------------------------------------------------------------
    def _build_results_section(self, row: int) -> None:
        sec = ctk.CTkFrame(self.scroll)
        sec.grid(row=row, column=0, padx=8, pady=4, sticky="nsew")
        sec.columnconfigure(0, weight=1)
        sec.rowconfigure(1, weight=1)
        ctk.CTkLabel(
            sec, text="5. Results",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).grid(row=0, column=0, padx=6, pady=4, sticky="w")

        # Matplotlib figure with 3 panels
        self.fig = Figure(figsize=(11, 6), dpi=90)
        self.canvas = FigureCanvasTkAgg(self.fig, master=sec)
        self.canvas.get_tk_widget().grid(row=1, column=0, padx=4, pady=4, sticky="nsew")

        # Status text area
        self.status = ctk.CTkTextbox(sec, height=110, font=ctk.CTkFont(size=11))
        self.status.grid(row=2, column=0, padx=4, pady=4, sticky="ew")
        self._log("Ready.  Press 'Load example (graphene)' to populate, then 'Run'.")

    # =====================================================================
    # Atom list helpers
    # =====================================================================
    def _add_or_update_atom(self) -> None:
        el = self.atom_element.get().strip()
        pos = self.atom_pos.get().strip()
        orbs = self.atom_orb.get().strip()
        if not el or not pos:
            messagebox.showwarning("Atom", "Element and position are required.")
            return
        try:
            pos_tuple = tuple(float(x.strip()) for x in pos.split(","))
            if len(pos_tuple) != 3:
                raise ValueError
        except Exception:
            messagebox.showerror("Atom", f"Position must be 'x, y, z' (got {pos!r}).")
            return
        orb_list = [o.strip() for o in orbs.split(",") if o.strip()] or None
        new_atom = Atom(el, pos_tuple, orbitals=orb_list)

        # Replace if same element+position already exists, else append
        replaced = False
        for i, a in enumerate(self.atoms):
            if a.element == new_atom.element and np.allclose(a.position, new_atom.position):
                self.atoms[i] = new_atom
                replaced = True
                break
        if not replaced:
            self.atoms.append(new_atom)
        self._refresh_atom_tree()

    def _remove_atom(self) -> None:
        sel = self.atom_tree.selection()
        if not sel:
            return
        idx = int(sel[0])
        if 0 <= idx < len(self.atoms):
            del self.atoms[idx]
            self._refresh_atom_tree()

    def _on_atom_select(self, _evt) -> None:
        sel = self.atom_tree.selection()
        if not sel:
            return
        idx = int(sel[0])
        if 0 <= idx < len(self.atoms):
            a = self.atoms[idx]
            self.atom_element.delete(0, "end")
            self.atom_element.insert(0, a.element)
            self.atom_pos.delete(0, "end")
            self.atom_pos.insert(0, ", ".join(f"{p:.4f}" for p in a.position))
            self.atom_orb.delete(0, "end")
            self.atom_orb.insert(0, ", ".join(a.orbitals or []))

    def _refresh_atom_tree(self) -> None:
        for row in self.atom_tree.get_children():
            self.atom_tree.delete(row)
        for i, a in enumerate(self.atoms):
            self.atom_tree.insert(
                "", "end", iid=str(i),
                values=(a.element,
                        f"{a.position[0]:.4f}",
                        f"{a.position[1]:.4f}",
                        f"{a.position[2]:.4f}",
                        ", ".join(a.orbitals or [])),
            )

    # =====================================================================
    # Parsing / state
    # =====================================================================
    def _parse_vec(self, s: str, default: np.ndarray) -> np.ndarray:
        try:
            return np.asarray([float(x.strip()) for x in s.split(",")], dtype=float)
        except Exception:
            return default

    def _parse_overrides(self, s: str) -> dict:
        out: dict = {}
        for piece in s.split(","):
            piece = piece.strip()
            if not piece or ":" not in piece:
                continue
            k, v = piece.split(":", 1)
            try:
                out[k.strip()] = float(v.strip())
            except ValueError:
                continue
        return out

    def _load_preset(self, name: str) -> None:
        if name not in PRESETS:
            return
        p = PRESETS[name]
        lat = p["lattice"]()
        self.lattice_a1 = np.asarray(lat.a1, dtype=float)
        self.lattice_a2 = np.asarray(lat.a2, dtype=float)
        self.lattice_a3 = np.asarray(lat.a3, dtype=float)
        self.a1_entry.delete(0, "end")
        self.a1_entry.insert(0, ", ".join(f"{x:.4f}" for x in self.lattice_a1))
        self.a2_entry.delete(0, "end")
        self.a2_entry.insert(0, ", ".join(f"{x:.4f}" for x in self.lattice_a2))
        self.a3_entry.delete(0, "end")
        self.a3_entry.insert(0, ", ".join(f"{x:.4f}" for x in self.lattice_a3))

        self.atoms = list(p["atoms"]())
        self._refresh_atom_tree()

        hop = p["hopping"]()
        self.cutoff_factor.set(hop.cutoff_factor)
        self.decay_length.set(hop.decay_length)
        self.t0_overrides_str.set(
            ", ".join(f"{k}: {v}" for k, v in hop.t0.items()) or ""
        )
        self.r_ref_overrides_str.set(
            ", ".join(f"{k}: {v}" for k, v in hop.r_ref.items()) or ""
        )

        self.sigma_form_var.set(p["sigma_form"])
        self._rebuild_sigma_param_editor()
        for var, val in zip(self.sigma_param_vars, p["sigma_params"]):
            var.set(str(val))

        self.kx_min.set(p["k_range"][0])
        self.kx_max.set(p["k_range"][1])
        self.ky_min.set(p["k_range"][0])
        self.ky_max.set(p["k_range"][1])
        self.eb_min.set(p["eb_range"][0])
        self.eb_max.set(p["eb_range"][1])
        self.n_kx.set(p["n_kx"])
        self.n_ky.set(p["n_ky"])
        self.n_eb.set(p["n_eb"])
        self.band_index.set(p["band_index"])
        self.tag.set(name)
        self._log(f"Loaded preset: {name}")

    def _build_crystal(self) -> TBCrystal:
        # Lattice
        a1 = self._parse_vec(self.a1_entry.get(), self.lattice_a1)
        a2 = self._parse_vec(self.a2_entry.get(), self.lattice_a2)
        a3 = self._parse_vec(self.a3_entry.get(), self.lattice_a3)
        lat = Lattice(a1=tuple(a1), a2=tuple(a2), a3=tuple(a3))

        # Atoms
        if not self.atoms:
            raise ValueError("No atoms defined.  Add at least one atom in section 1.")

        # Hopping
        t0 = self._parse_overrides(self.t0_overrides_str.get())
        r_ref = self._parse_overrides(self.r_ref_overrides_str.get())
        hop = HoppingParams(
            cutoff_factor=float(self.cutoff_factor.get()),
            decay_length=float(self.decay_length.get()),
            t0=t0,
            r_ref=r_ref,
        )
        return TBCrystal(atoms=list(self.atoms), lattice=lat, hopping=hop)

    def _build_k_eb(self) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        kx = np.linspace(float(self.kx_min.get()), float(self.kx_max.get()), int(self.n_kx.get()))
        n_ky = int(self.n_ky.get())
        if n_ky <= 1:
            ky = np.array([0.0])
        else:
            ky = np.linspace(float(self.ky_min.get()), float(self.ky_max.get()), n_ky)
        eb = np.linspace(float(self.eb_min.get()), float(self.eb_max.get()), int(self.n_eb.get()))
        return kx, ky, eb

    def _build_sigma_params(self) -> np.ndarray:
        return np.asarray([float(v.get()) for v in self.sigma_param_vars], dtype=float)

    # =====================================================================
    # Run + plot
    # =====================================================================
    def _run_pipeline(self) -> None:
        try:
            crystal = self._build_crystal()
        except Exception as e:
            messagebox.showerror("Crystal build failed", str(e))
            return
        if crystal.n_orbitals() <= int(self.band_index.get()):
            messagebox.showerror(
                "band_index",
                f"band_index {self.band_index.get()} >= n_orbitals {crystal.n_orbitals()}",
            )
            return
        try:
            kx, ky, eb = self._build_k_eb()
        except Exception as e:
            messagebox.showerror("Grid build failed", str(e))
            return
        form_name = self.sigma_form_var.get()
        try:
            sigma_params = self._build_sigma_params()
        except Exception as e:
            messagebox.showerror("Sigma params", str(e))
            return

        self._log(
            f"Running... crystal: {crystal.n_orbitals()} orbitals, "
            f"grid: {kx.size} x {ky.size} x {eb.size}, "
            f"Sigma: {form_name} {list(sigma_params)}"
        )
        self.parent.update_idletasks()

        try:
            A = compute_A_from_TB(
                crystal, kx, ky, eb, form_name, sigma_params,
                band_index=int(self.band_index.get()),
            )
            bands = crystal.band_structure(kx, ky)
        except Exception as e:
            messagebox.showerror("Pipeline failed", str(e))
            self._log(f"ERROR: {e}")
            return

        self.A = A
        self.kx = kx
        self.ky = ky
        self.eb = eb
        self.bands = bands
        self.last_crystal = crystal

        peak_idx = np.unravel_index(np.argmax(A), A.shape)
        peak_eb = eb[peak_idx[2]]
        peak_kx = kx[peak_idx[0]]
        peak_ky = ky[peak_idx[1]]
        self._log(
            f"OK.  A.shape = {A.shape},  peak = {A.max():.3f} at "
            f"(kx, ky, Eb) = ({peak_kx:.3f}, {peak_ky:.3f}, {peak_eb:.3f})"
        )
        self._plot_results(crystal, A, kx, ky, eb, bands)

    def _plot_results(
        self,
        crystal: TBCrystal,
        A: np.ndarray,
        kx: np.ndarray,
        ky: np.ndarray,
        eb: np.ndarray,
        bands: np.ndarray,
    ) -> None:
        self.fig.clear()
        gs = self.fig.add_gridspec(2, 2, hspace=0.45, wspace=0.35)
        ax_band = self.fig.add_subplot(gs[0, 0])
        ax_ak   = self.fig.add_subplot(gs[0, 1])
        ax_aeb  = self.fig.add_subplot(gs[1, 0])
        ax_info = self.fig.add_subplot(gs[1, 1])
        ax_info.axis("off")

        # (a) Band structure along the kx direction (ky index = 0 or middle)
        n_bands = bands.shape[0]
        for n in range(n_bands):
            if bands.ndim == 3:                       # (n_bands, n_kx, n_ky)
                row = bands[n, :, 0] if bands.shape[2] > 0 else bands[n, :]
            else:                                     # (n_bands, n_kx, n_ky, n_kz)
                row = bands[n, :, 0, 0]
            ax_band.plot(kx, row, label=f"band {n}")
        ax_band.axhline(0, color="k", linestyle=":", linewidth=0.6)
        ax_band.set_xlabel("kx")
        ax_band.set_ylabel("E (eV)")
        ax_band.set_title("Bare band (ky=0)")
        ax_band.legend(fontsize=8, loc="best")

        # (b) A at central Eb
        i_eb = eb.size // 2
        if A.ndim == 3:
            A_slice = A[:, :, i_eb]
        else:
            A_slice = A
        if ky.size == 1:
            ax_ak.plot(kx, A_slice, label="A(kx, Eb_center)")
            ax_ak.set_xlabel("kx")
            ax_ak.set_ylabel("A")
            ax_ak.set_title(f"A at Eb = {eb[i_eb]:.2f} eV  (1-D cut)")
        else:
            im = ax_ak.imshow(
                A_slice.T, origin="lower",
                extent=[kx[0], kx[-1], ky[0], ky[-1]],
                aspect="auto", cmap="viridis",
            )
            self.fig.colorbar(im, ax=ax_ak, fraction=0.046, pad=0.04)
            ax_ak.set_xlabel("kx")
            ax_ak.set_ylabel("ky")
            ax_ak.set_title(f"A at Eb = {eb[i_eb]:.2f} eV")

        # (c) A vs Eb at Gamma
        i_kx, i_ky = 0, 0
        if ky.size > 1:
            i_ky = ky.size // 2
        if A.ndim == 3:
            line = A[i_kx, i_ky, :]
        else:
            line = A.ravel()
        ax_aeb.plot(eb, line, label="A(Gamma, Eb)")
        ax_aeb.axvline(0, color="k", linestyle=":", linewidth=0.6)
        ax_aeb.set_xlabel("Eb (eV)")
        ax_aeb.set_ylabel("A")
        ax_aeb.set_title("A vs Eb at (kx=0, ky=0)")
        ax_aeb.legend(fontsize=8, loc="best")

        # (d) info
        ax_info.text(
            0.0, 1.0,
            f"orbitals: {crystal.n_orbitals()}\n"
            f"basis: {', '.join(crystal.basis_labels())[:80]}\n"
            f"grid: {kx.size} x {ky.size} x {eb.size}\n"
            f"A.shape: {A.shape}\n"
            f"A.min/max: {A.min():.3g} / {A.max():.3g}\n"
            f"Sigma: {self.sigma_form_var.get()}\n"
            f"params: {[float(v.get()) for v in self.sigma_param_vars]}",
            fontsize=9, verticalalignment="top", family="monospace",
        )

        self.canvas.draw_idle()

    # =====================================================================
    # Export
    # =====================================================================
    def _export_A(self) -> None:
        if self.A is None or self.last_crystal is None:
            messagebox.showinfo("Export", "Run the pipeline first (section 4).")
            return
        tag = self.tag.get().strip() or "my_crystal"
        form_name = self.sigma_form_var.get()
        band_index = int(self.band_index.get())
        npz_path = a_npz_path_for(tag, form_name, band_index)
        json_path = a_json_path_for(tag, form_name, band_index)
        sigma_params = self._build_sigma_params()
        md = build_metadata(self.last_crystal, form_name, sigma_params, band_index,
                            extra={
                                "n_kx": int(self.kx.size),
                                "n_ky": int(self.ky.size),
                                "n_eb": int(self.eb.size),
                            })
        try:
            write_A(npz_path, self.kx, self.ky, self.eb, self.A, md)
            write_A_metadata(json_path, md)
        except Exception as e:
            messagebox.showerror("Export failed", str(e))
            return
        self.last_npz_path = npz_path
        self._log(f"Exported: {npz_path}\n           {json_path}")

    # =====================================================================
    # Logging / lifecycle
    # =====================================================================
    def _log(self, msg: str) -> None:
        self.status.insert("end", msg + "\n")
        self.status.see("end")

    def on_open(self) -> None:
        self.config.register_module(self.module_name)
        self._log(f"Module '{self.module_name}' opened.")

    def on_close(self) -> None:
        self.cleanup()

# ============================================================================
# 26/32  clotho_gui/module_guis/simulation.py
# ============================================================================

"""
Simulation module - Matrix Element Calculation for ARPES.
Replaces placeholder with actual implementation.
"""
import sys
import os

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure
from mpl_toolkits.mplot3d import Axes3D

from clotho_gui.module_guis.base_module import BaseModuleGUI
from shared.events import EventType
from shared.models import Measurement, LightParameters, MappingParameters
from shared.config import SharedConfig

# Forward intensity pipeline (Step 2 of the simulation workflow).
# Imported here so the GUI can wire intensity parameters / read M caches
# without crossing into another module.
from clotho_gui.module_guis.intensity import (
    compute_intensity_from_M,
    compute_intensity_from_M_map,
    write_m_cache,
    read_m_cache,
    write_i_cache,
    read_i_cache,
    m_cache_path_for,
    i_cache_path_for,
    list_available_A_forms,
    default_a_params,
    get_a_form_param_spec,
)

# External A(k, Eb) binding — when the user has bound a TB-output
# (or any user-supplied) A file to the measurement, prefer that as
# the A source in Step 2 over the closed-form dropdown.
# NOTE: use the absolute import, not ``..utils.spectral_loader``:
# ``clotho_gui/main_gui.py`` puts the repo root on ``sys.path``,
# which makes ``module_guis`` a *top-level* package, so any
# ``..``-relative import falls off the top of the package
# hierarchy and Python raises
# "attempted relative import beyond top-level package".
from utils.spectral_loader import (
    load_bound_spectral_arrays,
)


class SimulationModule(BaseModuleGUI):
    """
    Matrix element simulation runner module.
    Provides:
    - Measurement selection
    - Orbital configuration (single or external)
    - Orbital-Only matrix element calculation
    - CD signal calculation (independent button)
    - 2D/3D visualization of results
    """

    # Single source of truth: shared/paths.py resolves this to an
    # absolute path under clotho_gui/data/, so the JSON file is the
    # same regardless of CWD.
    from shared.paths import MEASUREMENTS_FILE_PATH as MEASUREMENTS_FILE
    MEASUREMENTS_FILE_PATH = MEASUREMENTS_FILE

    def __init__(self, parent, main_gui):
        super().__init__(parent, main_gui)

        # State
        self.measurements = {}
        self.selected_id = None
        self.selected_measurement = None
        self.orbital_mode = "single"  # "single" or "external"
        self.external_file_path = None
        self.orbital_components = None
        self.matrix_element_result = None
        self.cd_result = None
        self.current_Kx = None
        self.current_Ky = None
        self.current_Kz = None
        self.current_E = None
        # For full Eb range calculation
        self.full_calculation_results = None  # Dictionary: Eb -> MatrixElements
        self.full_calculation_Eb_list = None  # List of Eb values
        self.current_eb_index = 0
        # Store Kx, Ky grids for KxKy display mode
        self.Kx_grid = None
        self.Ky_grid = None

        # ------------------------------------------------------------------
        # Step 2: ARPES intensity I(k, Eb) state
        # ------------------------------------------------------------------
        # Cached forward result, populated whenever the user clicks
        # "Run M Calculation" (then later "Run I Simulation").  Layout:
        #     self.I_map:      {Eb: I_grid (real ndarray)}
        #     self.I_Eb_list:  [Eb values present in I_map]
        #     self.I_Kx_map, .I_Ky_map: same shape as I_map but
        #         for the K coordinate at the matching Eb.
        #     self.I_A_form:   name of the spectral form used
        #     self.I_A_params: ndarray of the A parameters used
        #     self.I_index:    current index into I_Eb_list for the
        #         Eb-selector scrubber
        self.I_map = None
        self.I_Eb_list = None
        self.I_Kx_map = None
        self.I_Ky_map = None
        self.I_A_form = None
        self.I_A_params = None
        self.I_index = 0
        # Dynamic Tk variables for the spectral-form parameter editor.
        self.A_form_var = None          # tk.StringVar
        # A source toggle: "closed_form" uses the dropdown + param editor
        # (the original behaviour); "bound_spectral" uses the bound
        # A(k, Eb) file attached to the selected measurement via
        # Measurement.bound_spectral.  Default is "closed_form" so
        # existing saves behave identically.
        self.A_source_var = None        # tk.StringVar
        self._a_source_frame = None
        self._a_closed_form_frame = None
        self._a_bound_status_var = None
        self.A_param_vars = []          # list of tk.DoubleVar, rebuilt on form change

        # Create UI and load data
        self.create_widgets()
        self._load_measurements()
        self._subscribe_events()

    def create_widgets(self) -> None:
        """Create all module widgets - left/right split layout."""
        # Main container with left/right split
        main_container = tk.Frame(self.parent)
        main_container.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Left panel (300px width)
        left_panel = tk.Frame(main_container, width=300)
        left_panel.pack(side=tk.LEFT, fill=tk.BOTH, padx=(0, 5))
        left_panel.pack_propagate(False)

        self._create_left_panel(left_panel)

        # Right panel (flexible width)
        right_panel = tk.Frame(main_container)
        right_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self._create_right_panel(right_panel)

    def _create_left_panel(self, parent) -> None:
        """Create left panel: measurement selector + orbital controls."""

        # === Measurement Selection Section ===
        meas_frame = tk.LabelFrame(parent, text="Measurement", font=("Arial", 10, "bold"))
        meas_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 5))

        # Listbox with scrollbar
        list_container = tk.Frame(meas_frame)
        list_container.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        scrollbar = tk.Scrollbar(list_container)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.listbox = tk.Listbox(list_container, yscrollcommand=scrollbar.set,
                                  selectmode=tk.SINGLE, height=8, width=30)
        self.listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.listbox.yview)

        self.listbox.bind('<<ListboxSelect>>', self._on_select)
        self.listbox.bind('<Double-Button-1>', self._on_double_click)

        # Refresh button
        btn_frame = tk.Frame(list_container)
        btn_frame.pack(fill=tk.X, padx=2, pady=2)
        tk.Button(btn_frame, text="Refresh", command=self._load_measurements,
                  font=("Arial", 8)).pack(fill=tk.X)

        # Detail display
        self.detail_frame = tk.LabelFrame(meas_frame, text="Details", font=("Arial", 9, "bold"))
        self.detail_frame.pack(fill=tk.X, padx=5, pady=5)

        self.detail_label = tk.Label(self.detail_frame, text="Select a measurement",
                                     font=("Arial", 9), justify=tk.LEFT, anchor=tk.W)
        self.detail_label.pack(fill=tk.X, padx=5, pady=5)

        # === Orbital Configuration Section ===
        orbital_frame = tk.LabelFrame(parent, text="Orbital Configuration", font=("Arial", 10, "bold"))
        orbital_frame.pack(fill=tk.BOTH, expand=True)

        # Orbital mode selector
        mode_frame = tk.Frame(orbital_frame)
        mode_frame.pack(fill=tk.X, padx=5, pady=5)

        self.orbital_mode_var = tk.StringVar(value="single")
        tk.Radiobutton(mode_frame, text="Single Orbital (n,l,m)",
                       variable=self.orbital_mode_var, value="single",
                       command=self._on_orbital_mode_change).pack(anchor=tk.W)
        tk.Radiobutton(mode_frame, text="External Data (VASP PBAND)",
                       variable=self.orbital_mode_var, value="external",
                       command=self._on_orbital_mode_change).pack(anchor=tk.W)

        # Single mode controls
        self.single_frame = tk.LabelFrame(orbital_frame, text="Single Orbital", font=("Arial", 9))
        self.single_frame.pack(fill=tk.X, padx=5, pady=5)

        single_row = tk.Frame(self.single_frame)
        single_row.pack(fill=tk.X, padx=5, pady=5)

        tk.Label(single_row, text="n:").pack(side=tk.LEFT)
        self.n_var = tk.IntVar(value=3)
        n_spin = ttk.Spinbox(single_row, from_=1, to=7, textvariable=self.n_var, width=5)
        n_spin.pack(side=tk.LEFT, padx=(0, 10))

        tk.Label(single_row, text="l:").pack(side=tk.LEFT)
        self.l_var = tk.IntVar(value=1)
        l_spin = ttk.Spinbox(single_row, from_=0, to=6, textvariable=self.l_var, width=5)
        l_spin.pack(side=tk.LEFT, padx=(0, 10))

        tk.Label(single_row, text="m:").pack(side=tk.LEFT)
        self.m_var = tk.IntVar(value=0)
        m_spin = ttk.Spinbox(single_row, from_=-6, to=6, textvariable=self.m_var, width=5)
        m_spin.pack(side=tk.LEFT, padx=(0, 10))

        # Orbital name display
        self.orbital_name_label = tk.Label(self.single_frame, text="", font=("Arial", 11, "bold"), fg="blue")
        self.orbital_name_label.pack(pady=(0, 5))

        # Trace variables to update orbital name when n,l,m change
        self.n_var.trace_add('write', lambda *args: self._update_orbital_name())
        self.l_var.trace_add('write', lambda *args: self._update_orbital_name())
        self.m_var.trace_add('write', lambda *args: self._update_orbital_name())
        self._update_orbital_name()

        # External mode controls (hidden by default)
        self.external_frame = tk.LabelFrame(orbital_frame, text="External Data", font=("Arial", 9))
        self.external_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        tk.Label(self.external_frame, text="Orbital data file:").pack(anchor=tk.W, padx=5)

        path_row = tk.Frame(self.external_frame)
        path_row.pack(fill=tk.X, padx=5, pady=5)

        self.external_path_var = tk.StringVar()
        tk.Entry(path_row, textvariable=self.external_path_var, width=20).pack(side=tk.LEFT, fill=tk.X, expand=True)
        tk.Button(path_row, text="Browse...", command=self._browse_external_file, width=8).pack(side=tk.LEFT, padx=(5, 0))

        self.external_shape_label = tk.Label(self.external_frame, text="Shape: --", font=("Arial", 8), fg="gray")
        self.external_shape_label.pack(anchor=tk.W, padx=5)

        self.external_error_label = tk.Label(self.external_frame, text="", font=("Arial", 8), fg="red")
        self.external_error_label.pack(anchor=tk.W, padx=5)

        # Initially hide external frame
        self.external_frame.pack_forget()

        # Expected shape indicator
        shape_note = tk.Label(orbital_frame, text="Orbital shape must match K-space",
                              font=("Arial", 8), fg="gray", wraplength=250)
        shape_note.pack(side=tk.BOTTOM, pady=5)

    def _create_right_panel(self, parent) -> None:
        """Create right panel: calculation controls + results display."""
        # Mode selector section
        mode_section = tk.LabelFrame(parent, text="Calculation Mode", font=("Arial", 10, "bold"))
        mode_section.pack(fill=tk.X, padx=5, pady=5)

        self.calc_mode_var = tk.StringVar(value="orbital_only")
        tk.Radiobutton(mode_section, text="Orbital Only (Phase 1)",
                       variable=self.calc_mode_var, value="orbital_only",
                       state='normal').pack(anchor=tk.W, padx=5)
        tk.Radiobutton(mode_section, text="with Spin (Phase 2 - Coming Soon)",
                       variable=self.calc_mode_var, value="with_spin",
                       state='disabled').pack(anchor=tk.W, padx=5)

        # Polarization preview section
        preview_frame = tk.LabelFrame(parent, text="Polarization Preview", font=("Arial", 10, "bold"))
        preview_frame.pack(fill=tk.X, padx=5, pady=5)

        self.preview_fig = Figure(figsize=(4, 3), dpi=80)
        self.preview_ax = self.preview_fig.add_subplot(111, projection='3d')
        self.preview_canvas = FigureCanvasTkAgg(self.preview_fig, master=preview_frame)
        self.preview_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        self.pol_label = tk.Label(preview_frame, text="Polarization: P", font=("Arial", 9))
        self.pol_label.pack()

        # Display mode selector
        display_mode_frame = tk.LabelFrame(parent, text="Display Mode", font=("Arial", 10, "bold"))
        display_mode_frame.pack(fill=tk.X, padx=5, pady=5)

        self.display_mode_var = tk.StringVar(value="angle")
        tk.Radiobutton(display_mode_frame, text="Angle Space (AA vs Rotation)",
                       variable=self.display_mode_var, value="angle",
                       command=self._on_display_mode_change).pack(anchor=tk.W, padx=5)
        tk.Radiobutton(display_mode_frame, text="Kx-Ky Space (at specific Eb)",
                       variable=self.display_mode_var, value="kxky",
                       command=self._on_display_mode_change).pack(anchor=tk.W, padx=5)

        # Eb selector for KxKy mode
        self.eb_selector_frame = tk.Frame(parent)
        self.eb_selector_frame.pack(fill=tk.X, padx=5, pady=5)

        tk.Label(self.eb_selector_frame, text="Eb (eV):").pack(side=tk.LEFT)
        self.eb_var = tk.DoubleVar(value=-0.5)
        self.eb_spin = ttk.Spinbox(self.eb_selector_frame, from_=-10, to=0, increment=0.05,
                                    textvariable=self.eb_var, width=10)
        self.eb_spin.pack(side=tk.LEFT, padx=5)
        self.eb_range_label = tk.Label(self.eb_selector_frame, text="Range: -- to --", font=("Arial", 8))
        self.eb_range_label.pack(side=tk.LEFT, padx=5)

        # Initially hide Eb selector (shown only in KxKy mode)
        self.eb_selector_frame.pack_forget()

        # ------------------------------------------------------------------
        # Step 2: ARPES intensity I(k, Eb) panel
        # ------------------------------------------------------------------
        # The matrix element M(k, Eb) above is the **prerequisite** and
        # the computationally heavy step (Gaunt coefficients + Gegenbauer
        # + spherical harmonics).  I(k, Eb) = A^2 * |M|^2 is a single
        # multiplication by a user-supplied spectral function A(k, Eb) —
        # cheap and trivially re-runnable for any A form / parameter set
        # the user wants to explore.
        self._create_intensity_panel(parent)

        # Action buttons section
        btn_frame = tk.Frame(parent)
        btn_frame.pack(fill=tk.X, padx=5, pady=5)

        self.run_btn = tk.Button(btn_frame, text="Run Calculation", command=self._run_calculation,
                                  bg="#4CAF50", fg="white", width=15, font=("Arial", 10, "bold"))
        self.run_btn.pack(side=tk.LEFT, padx=2)

        self.run_all_btn = tk.Button(btn_frame, text="Run All (Full Eb)", command=self._run_full_calculation,
                                     bg="#FF9800", fg="white", width=15, font=("Arial", 10, "bold"))
        self.run_all_btn.pack(side=tk.LEFT, padx=2)

        self.cd_btn = tk.Button(btn_frame, text="Calculate CD Signal", command=self._run_cd_calculation,
                                 bg="#2196F3", fg="white", width=15, font=("Arial", 10, "bold"))
        self.cd_btn.pack(side=tk.LEFT, padx=2)

        self.save_btn = tk.Button(btn_frame, text="Save Results", command=self._save_results,
                                 bg="#4CAF50", fg="white", width=15, font=("Arial", 10, "bold"))
        self.save_btn.pack(side=tk.LEFT, padx=2)

        # Progress section
        progress_frame = tk.Frame(parent)
        progress_frame.pack(fill=tk.X, padx=5, pady=5)

        self.progress_var = tk.DoubleVar(value=0)
        self.progress_bar = ttk.Progressbar(progress_frame, variable=self.progress_var,
                                            maximum=100, length=300)
        self.progress_bar.pack(fill=tk.X)
        self.progress_label = tk.Label(progress_frame, text="Ready", font=("Arial", 9))
        self.progress_label.pack()

        # Results display section
        results_frame = tk.LabelFrame(parent, text="Results", font=("Arial", 10, "bold"))
        results_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Results notebook with tabs
        self.results_notebook = ttk.Notebook(results_frame)
        self.results_notebook.pack(fill=tk.BOTH, expand=True)

        # 2D Heatmap tab
        self.result_2d_frame = tk.Frame(self.results_notebook)
        self.results_notebook.add(self.result_2d_frame, text="2D Heatmap")
        self.result_2d_fig = Figure(figsize=(5, 4), dpi=80)
        self.result_2d_ax = self.result_2d_fig.add_subplot(111)
        self.result_2d_canvas = FigureCanvasTkAgg(self.result_2d_fig, master=self.result_2d_frame)
        self.result_2d_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        # 3D Surface tab
        self.result_3d_frame = tk.Frame(self.results_notebook)
        self.results_notebook.add(self.result_3d_frame, text="3D Surface")
        self.result_3d_fig = Figure(figsize=(5, 4), dpi=80)
        self.result_3d_ax = self.result_3d_fig.add_subplot(111, projection='3d')
        self.result_3d_canvas = FigureCanvasTkAgg(self.result_3d_fig, master=self.result_3d_frame)
        self.result_3d_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        # I(k, Eb) tab -- the Step-2 forward ARPES intensity. Populated
        # by _display_intensity_results() after the user clicks
        # "Compute I(k, Eb)".
        self.intensity_2d_frame = tk.Frame(self.results_notebook)
        self.results_notebook.add(self.intensity_2d_frame, text="I(k,Eb)")
        self.intensity_2d_fig = Figure(figsize=(5, 4), dpi=80)
        self.intensity_2d_ax = self.intensity_2d_fig.add_subplot(111)
        self.intensity_2d_canvas = FigureCanvasTkAgg(
            self.intensity_2d_fig, master=self.intensity_2d_frame
        )
        self.intensity_2d_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        # CD Result display (separate section, initially hidden)
        self.cd_result_frame = tk.LabelFrame(parent, text="CD Signal Result", font=("Arial", 10, "bold"))
        # Hidden by default, shown after CD calculation

        # Draw initial polarization preview
        self._update_polarization_preview()

    def _create_intensity_panel(self, parent) -> None:
        """Build the Step-2 'I(k, Eb) = A^2 * |M|^2' UI panel.

        Layout:
            [M cache status]   -- shows whether M is ready
            [Spectral form dropdown]
            [Dynamic param editor: 1 spinbox per A parameter]
            [Reset to default / use measurement A_params]
            [Compute I(k, Eb)] button
            [I cache status]   -- shows where the result was written
        """
        frame = tk.LabelFrame(parent, text="Intensity Simulation I(k, Eb) = A^2 * |M|^2  (Step 2)",
                              font=("Arial", 10, "bold"), fg="#0066AA")
        frame.pack(fill=tk.X, padx=5, pady=5)

        # ---- M cache status ------------------------------------------------
        self._m_cache_status_var = tk.StringVar(
            value="M cache: not computed yet - run M Calculation first"
        )
        m_status = tk.Label(frame, textvariable=self._m_cache_status_var,
                            font=("Arial", 8), fg="gray", justify=tk.LEFT, anchor=tk.W,
                            wraplength=600)
        m_status.pack(fill=tk.X, padx=5, pady=(5, 2))

        # ---- A source toggle ----------------------------------------------
        # Choose between closed-form (Lorentz / Fermi-liquid / ...) and a
        # bound external A(k, Eb) file attached to the measurement.
        source_row = tk.Frame(frame)
        source_row.pack(fill=tk.X, padx=5, pady=2)
        tk.Label(source_row, text="A source:", font=("Arial", 9, "bold")).pack(side=tk.LEFT)
        self.A_source_var = tk.StringVar(value="closed_form")
        source_combo = ttk.Combobox(
            source_row, textvariable=self.A_source_var,
            values=("closed_form", "bound_spectral"),
            state="readonly", width=20,
        )
        source_combo.pack(side=tk.LEFT, padx=5)
        source_combo.bind("<<ComboboxSelected>>", self._on_a_source_change)
        # Container that holds either the closed-form editor OR the
        # bound-spectral status line — only one is shown at a time.
        self._a_source_frame = tk.Frame(frame)
        self._a_source_frame.pack(fill=tk.X, padx=5, pady=2)

        # ---- Closed-form sub-frame (original layout) ---------------------
        self._a_closed_form_frame = tk.Frame(self._a_source_frame)

        form_row = tk.Frame(self._a_closed_form_frame)
        form_row.pack(fill=tk.X, padx=0, pady=2)
        tk.Label(form_row, text="A form:", font=("Arial", 9)).pack(side=tk.LEFT)
        self.A_form_var = tk.StringVar(value="lorentz")
        form_combo = ttk.Combobox(
            form_row, textvariable=self.A_form_var,
            values=list_available_A_forms(), state="readonly", width=20,
        )
        form_combo.pack(side=tk.LEFT, padx=5)
        form_combo.bind("<<ComboboxSelected>>", self._on_a_form_change)

        self._a_param_frame = tk.LabelFrame(self._a_closed_form_frame,
                                            text="A parameters",
                                            font=("Arial", 9))
        self._a_param_frame.pack(fill=tk.X, padx=0, pady=2)
        self._rebuild_a_param_editor()

        # ---- Bound-spectral sub-frame (status line) ----------------------
        self._a_bound_frame = tk.Frame(self._a_source_frame)
        self._a_bound_status_var = tk.StringVar(
            value="(no A bound — open Measurement Manager to bind an A file)"
        )
        tk.Label(
            self._a_bound_frame, textvariable=self._a_bound_status_var,
            font=("Arial", 9), fg="#444", justify=tk.LEFT, anchor=tk.W,
            wraplength=600,
        ).pack(fill=tk.X, padx=2, pady=2)
        self._refresh_a_source_visibility()

        # ---- Helper buttons -----------------------------------------------
        helper_row = tk.Frame(frame)
        helper_row.pack(fill=tk.X, padx=5, pady=2)

        tk.Button(helper_row, text="Reset to zeros",
                  command=self._reset_a_params_zeros,
                  font=("Arial", 8)).pack(side=tk.LEFT, padx=2)
        tk.Button(helper_row, text="Load saved A (this measurement)",
                  command=self._load_saved_a_params,
                  font=("Arial", 8)).pack(side=tk.LEFT, padx=2)
        tk.Button(helper_row, text="Compute I(k, Eb)",
                  command=self._run_intensity_simulation,
                  bg="#FF5722", fg="white",
                  font=("Arial", 9, "bold")).pack(side=tk.RIGHT, padx=2)

        # ---- I cache status -----------------------------------------------
        self._i_cache_status_var = tk.StringVar(value="I cache: not computed yet")
        i_status = tk.Label(frame, textvariable=self._i_cache_status_var,
                            font=("Arial", 8), fg="gray", justify=tk.LEFT, anchor=tk.W,
                            wraplength=600)
        i_status.pack(fill=tk.X, padx=5, pady=(2, 5))

    def _on_a_form_change(self, event=None) -> None:
        """Rebuild the param editor when the user picks a new A form."""
        self._rebuild_a_param_editor()

    def _on_a_source_change(self, event=None) -> None:
        """Switch between closed-form and bound-spectral panels."""
        self._refresh_a_source_visibility()

    def _refresh_a_source_visibility(self) -> None:
        """Show the closed-form editor OR the bound-spectral status line."""
        for child in self._a_source_frame.winfo_children():
            child.pack_forget()
        if not self.A_source_var:
            return
        src = self.A_source_var.get()
        if src == "bound_spectral":
            self._a_bound_frame.pack(fill=tk.X, padx=0, pady=2)
            self._refresh_bound_spectral_status()
        else:
            self._a_closed_form_frame.pack(fill=tk.X, padx=0, pady=2)

    def _refresh_bound_spectral_status(self) -> None:
        """Update the bound-spectral status line for the current measurement."""
        if self._a_bound_status_var is None:
            return
        meas = self.selected_measurement
        if meas is None:
            self._a_bound_status_var.set("(no measurement selected)")
            return
        bs = meas.bound_spectral
        if not bs.is_bound:
            self._a_bound_status_var.set(
                "(no A bound — open Measurement Manager to bind an A file)"
            )
            return
        summary_bits = [
            f"file: {os.path.basename(bs.a_mesh_file)}",
            f"shape: {tuple(bs.cached_a_shape)}",
            f"A range: [{bs.cached_a_min:.3g}, {bs.cached_a_max:.3g}]",
        ]
        if bs.cached_metadata_form:
            summary_bits.append(f"Σ={bs.cached_metadata_form}")
        if bs.cached_metadata_summary:
            summary_bits.append(bs.cached_metadata_summary)
        self._a_bound_status_var.set("  •  ".join(summary_bits))

    def _rebuild_a_param_editor(self) -> None:
        """Build one spinbox per parameter of the currently selected form."""
        for child in self._a_param_frame.winfo_children():
            child.destroy()
        self.A_param_vars = []

        form_name = self.A_form_var.get() if self.A_form_var else "lorentz"
        try:
            param_names, n_params = get_a_form_param_spec(form_name)
        except ValueError:
            return

        for i, pname in enumerate(param_names):
            row = i // 2
            col = (i % 2) * 2
            tk.Label(self._a_param_frame, text=pname + ":",
                     font=("Arial", 9)).grid(row=row, column=col, sticky=tk.W, padx=2, pady=1)
            var = tk.DoubleVar(value=0.0)
            spin = ttk.Spinbox(self._a_param_frame, from_=-1e6, to=1e6,
                               increment=0.1, textvariable=var, width=10)
            spin.grid(row=row, column=col + 1, sticky=tk.EW, padx=2, pady=1)
            self.A_param_vars.append(var)

        if (self.selected_measurement is not None
                and self.selected_measurement.a_form_name == form_name
                and len(self.selected_measurement.a_params) == n_params):
            for var, val in zip(self.A_param_vars, self.selected_measurement.a_params):
                var.set(float(val))

    def _get_a_params_array(self) -> np.ndarray:
        """Read the current A parameter editor values as an ndarray."""
        return np.array([var.get() for var in self.A_param_vars], dtype=float)

    def _reset_a_params_zeros(self) -> None:
        """Set every A parameter spinbox to 0."""
        for var in self.A_param_vars:
            var.set(0.0)

    def _load_saved_a_params(self) -> None:
        """Reload the A parameters previously stored on the measurement."""
        if self.selected_measurement is None:
            messagebox.showinfo("No measurement", "Select a measurement first")
            return
        if not self.selected_measurement.a_form_name:
            messagebox.showinfo("No saved A",
                                "This measurement has no saved A parameters yet")
            return
        self.A_form_var.set(self.selected_measurement.a_form_name)
        self._rebuild_a_param_editor()
        for var, val in zip(self.A_param_vars, self.selected_measurement.a_params):
            var.set(float(val))

    def _run_intensity_simulation(self) -> None:
        """Compute I = A^2 * |M|^2 from the cached M and the user's A.

        A source is chosen by the A_source dropdown:
          - "closed_form"  : use the A form dropdown + param editor
          - "bound_spectral": load A from the measurement's bound file
        """
        if self.selected_measurement is None:
            messagebox.showwarning("No Selection", "Select a measurement first")
            return
        cache_path = self.selected_measurement.m_cache_path
        if not cache_path or not os.path.exists(cache_path):
            messagebox.showwarning(
                "M not ready",
                "Run M Calculation (Step 1) first to populate the M cache"
            )
            return
        try:
            cache = read_m_cache(cache_path)
        except Exception as e:
            messagebox.showerror("Cache read failed", str(e))
            return

        M_map = cache["M_map"]      # dict {Eb: (Nx, Ny) ndarray (or 1D-flattened)}
        Kx_map = cache["Kx_map"]
        Ky_map = cache["Ky_map"]
        Eb_list = [float(e) for e in cache["eb_list"]]
        # Reconstruct the (Nx, Ny, NEb) shape of the M cache from the
        # dict-of-slices layout written by write_m_cache.
        NEb_M = len(Eb_list)
        first_Eb = Eb_list[0] if Eb_list else None
        if first_Eb is None or first_Eb not in M_map:
            messagebox.showerror(
                "Cache shape unknown",
                "M cache has no Eb slices; cannot derive (Nx, Ny).",
            )
            return
        first_slice = np.asarray(M_map[first_Eb])
        # The M cache may store slices in 2D (n_perp, n_angle) OR
        # 1D-flattened (n_perp*n_angle,) — both are documented in
        # :mod:`clotho_gui.module_guis.intensity` and arise depending
        # on the slit / mapping mode.  When the slice is 1D, recover
        # the 2D shape from the matching Kx_map / Ky_map entry, then
        # reshape every slice for the rest of the bound path.
        if first_slice.ndim == 2:
            Nx_M, Ny_M = first_slice.shape
        elif first_slice.ndim == 1:
            kx_first = np.asarray(Kx_map[first_Eb])
            ky_first = np.asarray(Ky_map[first_Eb])
            if kx_first.ndim == 2 and kx_first.size == first_slice.size:
                Nx_M, Ny_M = kx_first.shape
            elif ky_first.ndim == 2 and ky_first.size == first_slice.size:
                Nx_M, Ny_M = ky_first.shape
            else:
                # Last-resort: try a square reshape.  This is exact
                # for the typical 2D scan (e.g. 41x41 = 1681).
                n = first_slice.size
                sq = int(np.sqrt(n))
                if sq * sq == n:
                    Nx_M, Ny_M = sq, sq
                else:
                    messagebox.showerror(
                        "Cache shape unknown",
                        f"First M slice is 1D (size={n}); Kx_map is "
                        f"{kx_first.shape}. Cannot recover 2D shape.",
                    )
                    return
            # Reshape every M slice to 2D so the bound-spectral path
            # downstream can rely on (Nx, Ny) for each Eb.
            for Eb in Eb_list:
                slc = np.asarray(M_map[Eb])
                if slc.ndim == 1 and slc.size == Nx_M * Ny_M:
                    M_map[Eb] = slc.reshape(Nx_M, Ny_M)
                elif slc.ndim == 2 and slc.shape == (Nx_M, Ny_M):
                    pass  # already 2D
                else:
                    messagebox.showerror(
                        "Cache shape mismatch",
                        f"M slice at Eb={Eb} has shape "
                        f"{slc.shape}; expected (1D size {Nx_M*Ny_M}) "
                        f"or 2D ({Nx_M}, {Ny_M}).",
                    )
                    return
        else:
            messagebox.showerror(
                "Cache shape unknown",
                f"First M slice has shape {first_slice.shape}; "
                f"expected 2D (Nx, Ny) or 1D (Nx*Ny,).",
            )
            return
        Nx_M, Ny_M = int(Nx_M), int(Ny_M)

        # ---- Branch on A source -----------------------------------------
        source = self.A_source_var.get() if self.A_source_var else "closed_form"
        if source == "bound_spectral":
            # Reassemble M_map into a single (Nx, Ny, NEb) ndarray for
            # the bound path so I = A^2 * |M|^2 is a single element-wise
            # product.
            M_3d = np.empty((Nx_M, Ny_M, NEb_M), dtype=complex)
            for i, Eb in enumerate(Eb_list):
                M_3d[..., i] = np.asarray(M_map[Eb])
            self._run_intensity_simulation_bound(
                M_3d, Kx_map, Ky_map, Eb_list, Nx_M, Ny_M, NEb_M,
            )
        else:
            self._run_intensity_simulation_closed(M_map, Kx_map, Ky_map, Eb_list)

    def _run_intensity_simulation_closed(
        self, M_map, Kx_map, Ky_map, Eb_list,
    ) -> None:
        """Closed-form A path: dropdown + param editor."""
        form_name = self.A_form_var.get()
        try:
            A_params = self._get_a_params_array()
        except Exception as e:
            messagebox.showerror("Bad A params", f"Cannot read A parameters: {e}")
            return
        try:
            I_map = compute_intensity_from_M_map(
                M_map=M_map, Kx_map=Kx_map, Ky_map=Ky_map,
                A_form_name=form_name, A_params=A_params, Eb_list=Eb_list,
            )
        except Exception as e:
            messagebox.showerror("I computation failed", str(e))
            return
        self._finalize_intensity(
            I_map, Kx_map, Ky_map, Eb_list,
            a_form_name=form_name, a_params=A_params, source_tag=form_name,
        )

    def _run_intensity_simulation_bound(
        self, M_map, Kx_map, Ky_map, Eb_list,
        Nx_M: int, Ny_M: int, NEb_M: int,
    ) -> None:
        """Bound-spectral A path: load A from file, regrid both A
        and the cached M onto the Measurement's authoritative
        ``(Kx, Ky, Eb)`` grid, compute I = A^2 * |M|^2.

        Per the Step 9 refactor, the Measurement's own grid is the
        source of truth.  The bound A and the cached M are
        interpolated onto that grid via
        :mod:`clotho_gui.utils.regrid` using the user-chosen
        ``interp_method`` (linear / nearest / cubic).  Out-of-domain
        points are filled with 0.0 (A) or the source value (M, which
        has no "out-of-domain" concept — the user is expected to
        bind M on a grid that covers the Measurement's grid).
        """
        from clotho_gui.utils.regrid import regrid_3d
        from clotho_gui.utils.spectral_loader import (
            load_bound_spectral_arrays, recover_binding_axes,
        )

        meas = self.selected_measurement
        bs = meas.bound_spectral
        if not bs.is_bound:
            messagebox.showwarning(
                "A not bound",
                "No A is bound to this measurement. Open Measurement "
                "Manager and use 'Bind A(k, Eb) from file' first.",
            )
            return
        try:
            A_src, _meta = load_bound_spectral_arrays(bs)
            kx_src, ky_src, eb_src = recover_binding_axes(bs)
        except Exception as e:
            messagebox.showerror("A load failed", str(e))
            return

        # Measurement's authoritative grid — the only grid that
        # matters for I = A^2 * |M|^2 in Step 2.
        grid = meas.derive_phase_space_grid()
        if grid["shape"] == (0, 0, 0):
            messagebox.showerror(
                "Measurement has no grid",
                "Set angle/deflect/Eb ranges in Measurement Manager first."
            )
            return

        # Regrid A_src onto the Measurement's grid.
        method = bs.interp_method if bs.interp_method in ("linear", "nearest", "cubic") else "linear"
        try:
            A_meas = regrid_3d(
                kx_src, ky_src, eb_src, A_src,
                grid["kx"], grid["ky"], grid["eb"],
                method=method, out_of_domain_fill=0.0, fill_positive=True,
            )
        except Exception as e:
            messagebox.showerror("A regrid failed", str(e))
            return

        # Reassemble M_map into a 3-D ndarray on the M cache's grid.
        # The per-Eb 2-D slices in the M cache may be in either of
        # two layouts (both supported):
        #
        # 1. arpes.py real output: ``np.meshgrid(indexing='xy')``
        #    → shape ``(Ny, Nx)`` with Kx varying along axis=1
        #    and Ky varying along axis=0.
        # 2. Some tests / older code: ``kx[:, None] * ones((1, Ny))``
        #    → shape ``(Nx, Ny)`` with Kx varying along axis=0
        #    and Ky varying along axis=1.
        #
        # M_3d preserves the **slice's own layout** (no transpose
        # at this stage).  The transpose to (Nx, Ny, NEb) for
        # regrid_3d's convention happens *after* the axis-detection
        # step below, where we know which layout we have.
        if isinstance(M_map, dict):
            M_3d = None
            slice_layout = None  # 'ny_nx' or 'nx_ny'
            for i, Eb in enumerate(Eb_list):
                slice_ = M_map.get(float(Eb))
                if slice_ is None:
                    slice_ = M_map.get(Eb)
                if slice_ is None:
                    for k, v in M_map.items():
                        if abs(float(k) - float(Eb)) < 1e-9:
                            slice_ = v
                            break
                if slice_ is None:
                    messagebox.showerror(
                        "M cache key error",
                        f"Cannot find M slice for Eb={Eb} in M_map.",
                    )
                    return
                slice_ = np.asarray(slice_)
                if slice_.ndim == 1:
                    messagebox.showerror(
                        "M cache slice shape error",
                        f"M slice for Eb={Eb} is 1-D "
                        f"(shape {slice_.shape}); expected 2-D. "
                        f"Run Step 1 (M Calculation) again to "
                        f"regenerate the cache.",
                    )
                    return
                if M_3d is None:
                    M_3d = np.empty((slice_.shape[0], slice_.shape[1], NEb_M), dtype=complex)
                M_3d[..., i] = slice_
        else:
            M_3d = np.asarray(M_map)
        try:
            # Use the per-Eb Kx/Ky from the M cache (not the
            # Measurement's grid) as the source axes.
            m_kx = np.asarray(Kx_map.get(Eb_list[0]))
            m_ky = np.asarray(Ky_map.get(Eb_list[0]))
            # The M cache stores per-Eb Kx/Ky as 2-D meshgrids.
            # Two layouts are possible (both supported):
            #
            # 1. arpes.py real output: ``np.meshgrid(indexing='xy')``
            #    → shape ``(Ny, Nx)`` with Kx varying along axis=1
            #    and Ky varying along axis=0.
            # 2. Some tests / older code: ``kx[:, None] * ones((1, Ny))``
            #    → shape ``(Nx, Ny)`` with Kx varying along axis=0
            #    and Ky varying along axis=1.
            #
            # We detect which axis is Kx by checking which one has
            # **strictly monotonic** variation (Kx is the scan axis
            # — typically deflector columns — and is uniformly
            # sampled; Ky may be descending).  This is robust
            # against both layouts.
            #
            # History: an earlier version of this code always took
            # ``m_kx[:, 0] / m_ky[0, :]`` (assuming layout 1) which
            # for layout 2 yielded a 1-D Kx axis with Nx repeated
            # values — and scipy's RegularGridInterpolator rejected
            # the result with "The points in dimension 0 must be
            # strictly ascending or descending".
            if m_kx.ndim == 2 and m_ky.ndim == 2 and M_3d is not None:
                # Detect the cache layout by inspecting which
                # axis of m_kx has the scan-axis variation.  The
                # Kx axis is the one whose **length equals the
                # number of unique values** (the column scan is
                # strictly monotonic; the perpendicular Ky axis
                # has repeated values across the scan).
                # - For layout 1 (np.meshgrid(indexing='xy'),
                #   shape (Ny, Nx)): m_kx[0, :] has Nx unique
                #   values, m_kx[:, 0] has 1 unique value.
                # - For layout 2 (kx[:, None]*ones, shape
                #   (Nx, Ny)): m_kx[:, 0] has Nx unique values,
                #   m_kx[0, :] has 1 unique value.
                n_unique_row0 = len(np.unique(m_kx[0, :]))
                n_unique_col0 = len(np.unique(m_kx[:, 0]))
                if n_unique_col0 > n_unique_row0:
                    # Kx varies along axis=0 (more unique values
                    # along the first axis) — layout 2, shape
                    # (Nx, Ny).
                    kx_M = m_kx[:, 0]
                    ky_M = m_ky[0, :]
                else:
                    # Kx varies along axis=1 — layout 1
                    # (np.meshgrid(indexing='xy')), shape (Ny, Nx).
                    kx_M = m_kx[0, :]
                    ky_M = m_ky[:, 0]
            else:
                kx_M = m_kx.ravel()
                ky_M = m_ky.ravel()
            # regrid_3d expects ``values.shape == (Nx, Ny, NEb)``
            # (the standard Clotho convention used by
            # tb_spectral.write_A).  M_3d preserves the M cache's
            # own layout:
            #   - Layout 1 (arpes real, np.meshgrid): M_3d shape
            #     (Ny, Nx, NEb) → Kx varies along axis=1.
            #   - Layout 2 (test broadcast): M_3d shape
            #     (Nx, Ny, NEb) → Kx varies along axis=0.
            # Use the axis-detection result above to decide
            # whether to transpose.  ``kx_M`` is always of length
            # Nx in both cases.
            if M_3d.ndim == 3:
                if (
                    len(kx_M) == M_3d.shape[0]
                    and len(ky_M) == M_3d.shape[1]
                ):
                    # M_3d is already (Nx, Ny, NEb) — leave it
                    # alone (layout 2).
                    pass
                elif (
                    len(kx_M) == M_3d.shape[1]
                    and len(ky_M) == M_3d.shape[0]
                ):
                    # M_3d is (Ny, Nx, NEb) — transpose to
                    # (Nx, Ny, NEb) (layout 1).
                    M_3d = np.transpose(M_3d, (1, 0, 2))
                # If neither shape matches the axes, let regrid_3d
                # surface the shape-mismatch error.
            M_meas = regrid_3d(
                kx_M, ky_M, np.asarray(Eb_list), M_3d,
                grid["kx"], grid["ky"], grid["eb"],
                method="linear", out_of_domain_fill=0.0 + 0j,
                fill_positive=False,
            )
        except Exception as e:
            messagebox.showerror("M regrid failed", str(e))
            return

        # I = A^2 * |M|^2 on the Measurement's grid.
        I_3d_meas = (A_meas ** 2) * (np.abs(M_meas) ** 2)
        # The downstream _finalize_intensity expects a per-Eb
        # {Eb: 2D ndarray} dict.  We use the Measurement's Eb axis
        # and the Measurement's (Kx, Ky) plane.  Eb keys are kept
        # as the natural float values produced by ``grid["eb"]``
        # (typically ``np.arange``) — downstream consumers should
        # iterate ``Measurement.I_Eb_list`` rather than rebuilding
        # the keys from a different generator (linspace, etc.),
        # which would produce slightly different float values.
        eb_list_meas = list(grid["eb"])
        I_map = {float(e): I_3d_meas[..., i] for i, e in enumerate(eb_list_meas)}
        # Kx_map / Ky_map on the Measurement's grid (per-Eb 2-D).
        Kx_meas_grid = grid["kx"][:, None] * np.ones((1, grid["ky"].size))
        Ky_meas_grid = grid["ky"][None, :] * np.ones((grid["kx"].size, 1))
        Kx_map_out = {float(e): Kx_meas_grid for e in eb_list_meas}
        Ky_map_out = {float(e): Ky_meas_grid for e in eb_list_meas}

        # Cache the A parameters as the source tag — "bound_A" plus
        # the file basename gives the user a unique I_cache filename.
        src_tag = "bound_A"
        if bs.a_mesh_file:
            base = os.path.splitext(os.path.basename(bs.a_mesh_file))[0]
            src_tag = f"bound_A_{base}"[:60]   # cap filename length
        self._finalize_intensity(
            I_map, Kx_map_out, Ky_map_out, eb_list_meas,
            a_form_name="bound_spectral",
            a_params=np.array(list(grid["shape"]), dtype=float),
            source_tag=src_tag,
        )

    def _finalize_intensity(
        self,
        I_map, Kx_map, Ky_map, Eb_list,
        *,
        a_form_name: str,
        a_params: np.ndarray,
        source_tag: str,
    ) -> None:
        """Common tail: cache the result, refresh status, render."""
        self.I_map = I_map
        self.I_Eb_list = Eb_list
        self.I_Kx_map = Kx_map
        self.I_Ky_map = Ky_map
        self.I_A_form = a_form_name
        self.I_A_params = a_params
        self.I_index = 0

        try:
            i_path = i_cache_path_for(
                self.selected_measurement.id, source_tag
            )
            write_i_cache(
                i_path, Eb_list=Eb_list, I_map=I_map,
                a_form_name=a_form_name, a_params=a_params,
            )
            self.selected_measurement.i_cache_path = i_path
            self.selected_measurement.a_form_name = a_form_name
            self.selected_measurement.a_params = list(a_params)
            self._save_measurements()
            self._i_cache_status_var.set(
                f"I cache: Measurement_{self.selected_measurement.id:03d}"
                f"_I_{source_tag}.npz  ({len(Eb_list)} Eb values)"
            )
        except Exception as cache_err:
            self._i_cache_status_var.set(f"I cache: FAILED ({cache_err})")

        self._display_intensity_at_eb_index(0)

    def _display_intensity_at_eb_index(self, idx: int) -> None:
        """Show the I slice at Eb_list[idx] in the intensity results tab."""
        if self.I_map is None or self.I_Eb_list is None:
            return
        if not (0 <= idx < len(self.I_Eb_list)):
            return
        Eb = self.I_Eb_list[idx]
        I = self.I_map[Eb]
        Kx = self.I_Kx_map[Eb]
        Ky = self.I_Ky_map[Eb]
        title = (
            f"I(k, Eb) = A^2 * |M|^2  |  A={self.I_A_form}  |  "
            f"Eb={Eb:.3f} eV  |  {idx+1}/{len(self.I_Eb_list)}"
        )
        self._display_intensity_results(
            I, Kx_grid=self.Kx_grid, Ky_grid=self.Ky_grid, Kx_eb=Kx, Ky_eb=Ky,
            title=title,
        )
        self.I_index = idx

    def _display_intensity_results(self, intensity, Kx_grid=None, Ky_grid=None,
                                   Kx_eb=None, Ky_eb=None, title=None) -> None:
        """Render I(k, Eb) in the 'I(k,Eb)' tab (2D heatmap)."""
        if Kx_eb is not None and Ky_eb is not None and Kx_eb.shape == intensity.shape:
            x_data, y_data = Kx_eb, Ky_eb
            use_kxky = True
        elif Kx_grid is not None and Ky_grid is not None and Kx_grid.shape == intensity.shape:
            x_data, y_data = Kx_grid, Ky_grid
            use_kxky = True
        else:
            use_kxky = False

        for widget in self.intensity_2d_frame.winfo_children():
            widget.destroy()
        self.intensity_2d_fig = Figure(figsize=(5, 4), dpi=80)
        self.intensity_2d_ax = self.intensity_2d_fig.add_subplot(111)
        self.intensity_2d_canvas = FigureCanvasTkAgg(
            self.intensity_2d_fig, master=self.intensity_2d_frame
        )
        self.intensity_2d_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        if len(intensity.shape) == 2:
            if use_kxky:
                im = self.intensity_2d_ax.pcolormesh(
                    x_data, y_data, intensity, cmap='hot', shading='gouraud'
                )
                self.intensity_2d_ax.set_xlabel('Kx (A^-1)')
                self.intensity_2d_ax.set_ylabel('Ky (A^-1)')
            else:
                X, Y = np.meshgrid(np.arange(intensity.shape[1]),
                                   np.arange(intensity.shape[0]))
                im = self.intensity_2d_ax.pcolormesh(
                    X, Y, intensity, cmap='hot', shading='gouraud'
                )
                self.intensity_2d_ax.set_xlabel('col')
                self.intensity_2d_ax.set_ylabel('row')
            self.intensity_2d_fig.colorbar(im, ax=self.intensity_2d_ax, label='I (a.u.)')
        else:
            self.intensity_2d_ax.plot(intensity.ravel(), 'r-')
            self.intensity_2d_ax.set_xlabel('Data Index')
            self.intensity_2d_ax.set_ylabel('I (a.u.)')
            self.intensity_2d_ax.grid(True, alpha=0.3)
        self.intensity_2d_ax.set_title(title or 'I(k, Eb) intensity')
        self.intensity_2d_canvas.draw_idle()

    def _subscribe_events(self) -> None:
        """Subscribe to events from other modules."""
        self.subscribe_event(EventType.MEASUREMENT_SELECTED, self._on_measurement_selected)
        self.subscribe_event(EventType.MEASUREMENT_UPDATED, self._on_measurement_updated)
        self.subscribe_event(EventType.PREVIEW_REQUESTED, self._on_preview_requested)

    def _load_measurements(self) -> None:
        """Load measurements from JSON file."""
        import json
        if not os.path.exists(self.MEASUREMENTS_FILE):
            self.measurements = {}
            return

        with open(self.MEASUREMENTS_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)

        self.measurements = {}
        for m_data in data.get('measurements', []):
            m = Measurement.from_dict(m_data)
            self.measurements[m.id] = m

        self._refresh_list()

    def _save_measurements(self) -> None:
        """Save all measurements to JSON file."""
        import json
        data = {
            'next_id': max([m.id for m in self.measurements.values()] + [0]) + 1,
            'measurements': [m.to_dict() for m in self.measurements.values()]
        }
        os.makedirs(os.path.dirname(self.MEASUREMENTS_FILE) or '.', exist_ok=True)
        with open(self.MEASUREMENTS_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    def _refresh_list(self) -> None:
        """Refresh the measurement listbox."""
        self.listbox.delete(0, tk.END)
        for m in self.measurements.values():
            status = "[S]" if m.is_simulated else "[ ]"
            self.listbox.insert(tk.END, f"{status} {m.name} (ID:{m.id})")

    def _on_select(self, event) -> None:
        """Handle listbox selection."""
        selection = self.listbox.curselection()
        if not selection:
            return
        name_id = self.listbox.get(selection[0])
        try:
            self.selected_id = int(name_id.split("(ID:")[1].rstrip(")"))
        except:
            return

        if self.selected_id in self.measurements:
            self.selected_measurement = self.measurements[self.selected_id]
            self._show_measurement_details(self.selected_measurement)
            self._update_polarization_preview()
            # Refresh the bound-spectral status line so the user sees
            # the current measurement's A binding (or lack thereof).
            self._refresh_bound_spectral_status()

    def _on_double_click(self, event) -> None:
        """Handle double-click on listbox item."""
        # Could open edit dialog here
        pass

    def _show_measurement_details(self, measurement: Measurement) -> None:
        """Show measurement details in the detail panel."""
        lp = measurement.light_params

        details = (
            f"Name: {measurement.name}\n"
            f"Mode: {measurement.mode}\n"
            f"Mapping: {measurement.mapping_type}\n"
            f"-------------------\n"
            f"hv={lp.hv} eV\n"
            f"Azimuth={lp.light_azimuth}°\n"
            f"Elevation={lp.light_elevation}°\n"
            f"Pol={lp.light_polType}\n"
            f"Slit={lp.slit}\n"
            f"-------------------\n"
            f"Omega={lp.omega}°\n"
            f"Theta={lp.theta}°\n"
            f"Phi={lp.phi}°"
        )
        self.detail_label.config(text=details)

    def _on_measurement_selected(self, event) -> None:
        """Handle MEASUREMENT_SELECTED event from other modules."""
        measurement_id = event.data.get('measurement_id')
        if measurement_id and measurement_id in self.measurements:
            self.listbox.selection_clear(0, tk.END)
            # Find and select the item in listbox
            for i in range(self.listbox.size()):
                if f"(ID:{measurement_id})" in self.listbox.get(i):
                    self.listbox.selection_set(i)
                    self.listbox.activate(i)
                    break
            self._on_select(None)

    def _on_measurement_updated(self, event) -> None:
        """Handle MEASUREMENT_UPDATED event."""
        self._load_measurements()

    def _on_preview_requested(self, event) -> None:
        """Handle PREVIEW_REQUESTED event - update K-space data."""
        measurement_data = event.data.get('measurement')
        if not measurement_data:
            return

        # Update K-space data from preview
        Kx = event.data.get('Kx')
        Ky = event.data.get('Ky')
        Kz = event.data.get('Kz')
        E = event.data.get('E')

        if Kx is not None:
            self.current_Kx = Kx
        if Ky is not None:
            self.current_Ky = Ky
        if Kz is not None:
            self.current_Kz = Kz
        if E is not None:
            self.current_E = E

    def _on_orbital_mode_change(self) -> None:
        """Handle orbital mode radiobutton change."""
        self.orbital_mode = self.orbital_mode_var.get()

        if self.orbital_mode == "single":
            self.single_frame.pack(fill=tk.X, padx=5, pady=5)
            self.external_frame.pack_forget()
        else:
            self.single_frame.pack_forget()
            self.external_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

    def _on_display_mode_change(self) -> None:
        """Handle display mode radiobutton change."""
        display_mode = self.display_mode_var.get()

        if display_mode == "kxky":
            self.eb_selector_frame.pack(fill=tk.X, padx=5, pady=5)
            # Update Eb range label if measurement is selected
            if self.selected_measurement:
                pp = self.selected_measurement.params
                self.eb_range_label.config(text=f"Range: {pp.Eb_start:.2f} to {pp.Eb_end:.2f} eV")
                # Set default Eb to middle of range
                default_eb = (pp.Eb_start + pp.Eb_end) / 2
                self.eb_var.set(default_eb)
        else:
            self.eb_selector_frame.pack_forget()

    def _browse_external_file(self) -> None:
        """Browse for external orbital data file."""
        filename = filedialog.askopenfilename(
            title="Select Orbital Data File",
            filetypes=[("Text files", "*.txt"), ("NumPy files", "*.npy"), ("All files", "*.*")]
        )
        if filename:
            self.external_path_var.set(filename)
            self._load_external_file(filename)

    def _update_orbital_name(self) -> None:
        """Update orbital name display based on n, l, m values.

        The trace callbacks wired to ``n_var``/``l_var``/``m_var`` can
        fire while the linked ``ttk.Spinbox`` is in a transient
        state (widget destruction/recreation during a tab swap, focus
        changes from button clicks, partial user input, etc.) — in
        that case the underlying Tcl value of the IntVar is the empty
        string and ``.get()`` raises ``TclError: expected integer but
        got ""``.  We treat that transient state as "no-op" so the
        user-facing I(k, Eb) computation (Step 2) is not interrupted
        by a UI noise exception.
        """
        try:
            n = self.n_var.get()
            l = self.l_var.get()
            m = self.m_var.get()
        except (tk.TclError, ValueError):
            # IntVar/DoubleVar holds an empty string momentarily.
            # Skip this trace — the next legitimate write will set
            # the label correctly.
            return

        # Orbital name mapping based on l and m (using scientific notation)
        if l == 0:
            orb_name = 's'
        elif l == 1:
            if m == -1:
                orb_name = 'py'
            elif m == 0:
                orb_name = 'pz'
            elif m == 1:
                orb_name = 'px'
            else:
                orb_name = f'p(m={m})'
        elif l == 2:
            if m == -2:
                orb_name = 'dxy'
            elif m == -1:
                orb_name = 'dyz'
            elif m == 0:
                orb_name = 'dz2'
            elif m == 1:
                orb_name = 'dxz'
            elif m == 2:
                orb_name = 'dx2-y2'
            else:
                orb_name = f'd(m={m})'
        elif l == 3:
            if m == -3:
                orb_name = 'fy(3x2-y2)'
            elif m == -2:
                orb_name = 'fxyz'
            elif m == -1:
                orb_name = 'fyz2'
            elif m == 0:
                orb_name = 'fz3'
            elif m == 1:
                orb_name = 'fxz2'
            elif m == 2:
                orb_name = 'fz(x2-y2)'
            elif m == 3:
                orb_name = 'fx(x2-3y2)'
            else:
                orb_name = f'f(m={m})'
        elif l == 4:
            if m == -4:
                orb_name = 'g_xy(x2-y2)'
            elif m == -3:
                orb_name = 'g_xyz'
            elif m == -2:
                orb_name = 'g_xz(y2-z2)'
            elif m == -1:
                orb_name = 'g_yz(x2-z2)'
            elif m == 0:
                orb_name = 'g_z4'
            elif m == 1:
                orb_name = 'g_xz3'
            elif m == 2:
                orb_name = 'g_yz3'
            elif m == 3:
                orb_name = 'g_z(x2-y2)'
            elif m == 4:
                orb_name = 'g_x4y4'
            else:
                orb_name = f'g(m={m})'
        else:
            orb_name = f'l={l},m={m}'

        self.orbital_name_label.config(text=f"Orbital: {n}{orb_name}")

    def _load_external_file(self, filepath: str) -> None:
        """Load orbital components from external file."""
        try:
            if filepath.endswith('.npy'):
                data = np.load(filepath)
            else:
                data = np.loadtxt(filepath)

            self.orbital_components = data
            self.external_shape_label.config(text=f"Shape: {data.shape}")
            self.external_error_label.config(text="")

            # Store for later validation
            self.external_file_path = filepath

        except Exception as e:
            self.external_error_label.config(text=f"Error loading file: {e}")
            self.orbital_components = None

    def _load_kxkykz_file(self, filepath: str, fmt: str) -> tuple:
        """Load Kx, Ky, Kz from file. Supports txt, csv, npy."""
        if fmt == "npy":
            data = np.load(filepath)
        elif fmt == "csv":
            data = np.loadtxt(filepath, delimiter=',')
        else:
            data = np.loadtxt(filepath)
        Kx = data[:, 0]
        Ky = data[:, 1]
        Kz = data[:, 2]
        return Kx, Ky, Kz

    def _load_kxky_file(self, filepath: str, fmt: str) -> tuple:
        """Load Kx, Ky from file."""
        if fmt == "npy":
            data = np.load(filepath)
        elif fmt == "csv":
            data = np.loadtxt(filepath, delimiter=',')
        else:
            data = np.loadtxt(filepath)
        return data[:, 0], data[:, 1]

    def _load_kxkyeb_file(self, filepath: str, fmt: str, has_intensity: bool) -> tuple:
        """Load Kx, Ky, Eb from file, optionally with Intensity.

        Returns:
            tuple: (Kx, Ky, Eb) or (Kx, Ky, Eb, Intensity) if has_intensity=True
        """
        if fmt == "npy":
            data = np.load(filepath)
        elif fmt == "csv":
            data = np.loadtxt(filepath, delimiter=',')
        else:
            data = np.loadtxt(filepath)

        if has_intensity:
            return data[:, 0], data[:, 1], data[:, 2], data[:, 3]
        else:
            return data[:, 0], data[:, 1], data[:, 2]

    def _load_energy_file(self, filepath: str, fmt: str) -> np.ndarray:
        """Load Eb (binding energy) from file."""
        if fmt == "npy":
            return np.load(filepath)
        elif fmt == "csv":
            return np.loadtxt(filepath, delimiter=',')
        return np.loadtxt(filepath)

    def _load_orbital_vector_file(self, filepath: str, fmt: str) -> np.ndarray:
        """Load orbital vectors (columns: s, px, py, pz, dxy, dyz, dz2, dxz, dx2-y2)."""
        if fmt == "npy":
            return np.load(filepath)
        elif fmt == "csv":
            return np.loadtxt(filepath, delimiter=',')
        return np.loadtxt(filepath)

    def _load_orbital_basis_file(self, filepath: str) -> list:
        """Load orbital basis names from file (one per row)."""
        with open(filepath, 'r') as f:
            return [line.strip() for line in f if line.strip()]

    def _parse_orbital_components(self, orbital_data: np.ndarray, custom_basis_order: str = None) -> dict:
        """Parse orbital vector data into components dict.

        Args:
            orbital_data: array of shape (n_points, n_orbitals)
            custom_basis_order: comma-separated basis names, e.g., "s,px,py,pz,dxy,dyz,dz2,dxz,dx2-y2"

        Returns:
            dict: {basis_name: array of values}
        """
        if custom_basis_order:
            basis_names = [b.strip() for b in custom_basis_order.split(',')]
        else:
            # Default VASP PBAND order
            basis_names = ['s', 'py', 'pz', 'px', 'dxy', 'dyz', 'dz2', 'dxz', 'dx2y2']

        orb_components = {}
        for i, name in enumerate(basis_names):
            if i < orbital_data.shape[1]:
                orb_components[name] = orbital_data[:, i]
        return orb_components

    def _calc_kz_from_energy(self, Kx: np.ndarray, Ky: np.ndarray, Eb: np.ndarray,
                             hv: float, work_func: float) -> np.ndarray:
        """Calculate Kz from energy conservation.

        Ekin = hv - work_func - Eb  (Eb is negative for binding energy)
        K^2 = (0.5123167183023806)^2 * Ekin
        Kz = sqrt(max(0, K^2 - Kx^2 - Ky^2))
        """
        angleMomentumFactor = 0.5123167183023806
        Ekin = hv - work_func - Eb
        K_sq = (angleMomentumFactor ** 2) * np.maximum(Ekin, 0)
        Kz_sq = np.maximum(0, K_sq - Kx**2 - Ky**2)
        return np.sqrt(Kz_sq)

    def _validate_orbital_shape(self, data_shape, kspace_shape) -> bool:
        """Validate that orbital data shape matches K-space shape."""
        if len(kspace_shape) == 2 and len(data_shape) == 2:
            return data_shape == kspace_shape
        elif len(kspace_shape) == 3 and len(data_shape) == 3:
            return data_shape == kspace_shape
        return False

    def _generate_kspace_from_measurement(self, measurement: Measurement, Eb=None):
        """
        Generate K-space grid from measurement parameters.

        Args:
            measurement: Measurement object with light_params and params
            Eb: Specific binding energy for KxKy mode (None for angle mode)

        Returns:
            Kx, Ky, Kz, Kx_grid, Ky_grid
        """
        from module_guis.arpes import arpes as ArpesClass

        lp = measurement.light_params
        pp = measurement.params

        # Calculate kinetic energy
        hv = lp.hv
        work_func = pp.work_func
        if Eb is not None:
            # KxKy mode: use specific Eb
            Ekin = hv - work_func + Eb  # Eb is negative for binding energy
            Eb_display = Eb
        else:
            # Angle mode: use Fermi level (Eb=0)
            Ekin = hv - work_func
            Eb_display = 0.0

        angleMomentumFactor = 0.5123167183023806  # A^-1 / sqrt(eV)
        kmag = angleMomentumFactor * np.sqrt(Ekin)
        E_fermi = hv - work_func

        Kx_grid = None
        Ky_grid = None

        # Get angles from measurement
        if measurement.mode == 'simulation_lab':
            if measurement.mapping_type == 'deflector':
                # Deflector mode - use deflect angles
                if lp.slit == 'xy':
                    # 2D deflector scan - full spherical coverage in k-space
                    # AA is polar emission angle, BB is azimuthal angle (0 to 360 degrees)
                    # T matrix is fixed at base sample rotation (no deflect angle offset)
                    n_angle = self.selected_measurement.mcp_pixels
                    n_deflect = self.selected_measurement.mcp_pixels

                    # AA from -slit_angle to +slit_angle (symmetric cone around surface normal)
                    AA_deg = np.linspace(-pp.slit_angle / 2 + 90, pp.slit_angle / 2 + 90, n_angle)
                    # BB from 0 to 360 (full azimuthal rotation)
                    BB_deg = np.linspace(0, 360, n_deflect)
                    AA, BB = np.radians(AA_deg), np.radians(BB_deg)

                    # Create arpes instance at base sample rotation for slit='xy'
                    arpes_inst = ArpesClass(
                        hv=hv, work_func=work_func,
                        light_azimuth=lp.light_azimuth,
                        light_elevation=lp.light_elevation,
                        light_roll=lp.light_roll,
                        slit=lp.slit,
                        omega=lp.omega, theta=lp.theta, phi=lp.phi,
                        light_polType=lp.light_polType,
                        Pol_Chi=lp.Pol_Chi, Pol_delta=lp.Pol_delta,
                        slitAcceptedAngle=pp.slit_angle,
                        mcpPixels={'angle': self.selected_measurement.mcp_pixels, 'Ek': self.selected_measurement.mcp_pixels}
                    )
                    # Fixed T matrix at base sample rotation
                    arpes_inst.gen_Rmatrix()
                    arpes_inst.gen_Tmatrix()

                    # Generate meshgrid for AA and BB
                    AA_grid, BB_grid = np.meshgrid(AA, BB, indexing='ij')
                    AA_flat = AA_grid.flatten()
                    BB_flat = BB_grid.flatten()

                    KK = kmag
                    k_para = KK * np.cos(AA_flat)
                    k_perp = KK * np.sin(AA_flat)

                    # LAB frame K vectors: spherical coordinates -> Cartesian
                    KKx_lab = k_para * np.cos(BB_flat)
                    KKy_lab = k_perp
                    KKz_lab = k_para * np.sin(BB_flat)

                    # Transform from LAB frame to SAMPLE frame using T matrix
                    K_lab = np.array([KKx_lab, KKy_lab, KKz_lab])
                    K_sample = arpes_inst.T @ K_lab

                    Kx = K_sample[0]
                    Ky = K_sample[1]
                    Kz = K_sample[2]

                    # Reshape to 2D grid
                    Kx = Kx.reshape(n_deflect, n_angle)
                    Ky = Ky.reshape(n_deflect, n_angle)
                    Kz = Kz.reshape(n_deflect, n_angle)

                    # Store grids for KxKy display
                    Kx_grid = Kx
                    Ky_grid = Ky
                else:
                    # 1D deflector scan with slit='x' or slit='y'
                    # Use angle parameters for scan, with proper T matrix transformation
                    # This replicates mechanical mode logic for deflector geometry
                    angle_start = pp.angle_start
                    angle_end = pp.angle_end
                    angle_step = pp.angle_step if pp.angle_step > 0 else 1.0
                    perp_angles = np.arange(angle_start, angle_end + angle_step/2, angle_step)

                    n_angle = self.selected_measurement.mcp_pixels
                    AA_deg = np.linspace(-pp.slit_angle / 2 + 90, pp.slit_angle / 2 + 90, n_angle)
                    AA = np.radians(AA_deg)

                    Kx_list, Ky_list, Kz_list = [], [], []

                    for perp_angle in perp_angles:
                        if lp.slit == 'x':
                            theta = lp.theta + perp_angle
                            phi = lp.phi
                        else:
                            theta = lp.theta
                            phi = lp.phi + perp_angle

                        # Create arpes instance for this deflect angle
                        arpes_inst = ArpesClass(
                            hv=hv, work_func=work_func,
                            light_azimuth=lp.light_azimuth,
                            light_elevation=lp.light_elevation,
                            light_roll=lp.light_roll,
                            slit=lp.slit,
                            omega=lp.omega, theta=theta, phi=phi,
                            light_polType=lp.light_polType,
                            Pol_Chi=lp.Pol_Chi, Pol_delta=lp.Pol_delta,
                            slitAcceptedAngle=pp.slit_angle,
                            mcpPixels={'angle': self.selected_measurement.mcp_pixels, 'Ek': self.selected_measurement.mcp_pixels}
                        )
                        arpes_inst.gen_Rmatrix()
                        arpes_inst.gen_Tmatrix()

                        # Fixed emission at AA=90°
                        if lp.slit == 'x':
                            KKx = kmag * np.cos(np.radians(90))
                            KKy = kmag * np.sin(np.radians(90))
                        else:
                            KKx = kmag * np.cos(np.radians(90))
                            KKy = kmag * np.sin(np.radians(90))
                        KKz = 0

                        K_sample = arpes_inst.T @ np.array([KKx, KKy, KKz])

                        for a in AA:
                            if lp.slit == 'x':
                                kx = kmag * np.cos(a)
                                ky = kmag * np.sin(a)
                                kz = 0
                            else:
                                kx = 0
                                ky = kmag * np.sin(a)
                                kz = kmag * np.cos(a)

                            K_lab = np.array([kx, ky, kz])
                            K_s = arpes_inst.T @ K_lab
                            Kx_list.append(K_s[0])
                            Ky_list.append(K_s[1])
                            Kz_list.append(K_s[2])

                    Kx = np.array(Kx_list)
                    Ky = np.array(Ky_list)
                    Kz = np.array(Kz_list)

                    # Reshape to 2D grid: (n_perp, n_angle)
                    n_perp = len(perp_angles)
                    Kx = Kx.reshape(n_perp, n_angle)
                    Ky = Ky.reshape(n_perp, n_angle)
                    Kz = Kz.reshape(n_perp, n_angle)

                    # Store grids for KxKy display
                    Kx_grid = Kx
                    Ky_grid = Ky
            else:
                # Mechanical mode - use angle range
                angle_start = pp.angle_start
                angle_end = pp.angle_end
                angle_step = pp.angle_step
                perp_angles = np.arange(angle_start, angle_end + angle_step/2, angle_step)

                n_angle = self.selected_measurement.mcp_pixels
                AA_deg = np.linspace(-pp.slit_angle / 2 + 90, pp.slit_angle / 2 + 90, n_angle)
                AA = np.radians(AA_deg)

                Kx_list, Ky_list, Kz_list = [], [], []

                for perp_angle in perp_angles:
                    if lp.slit == 'x':
                        theta = lp.theta + perp_angle
                        phi = lp.phi
                    else:
                        theta = lp.theta
                        phi = lp.phi + perp_angle

                    # Create arpes instance for this angle
                    arpes_inst = ArpesClass(
                        hv=hv, work_func=work_func,
                        light_azimuth=lp.light_azimuth,
                        light_elevation=lp.light_elevation,
                        light_roll=lp.light_roll,
                        slit=lp.slit,
                        omega=lp.omega, theta=theta, phi=phi,
                        light_polType=lp.light_polType,
                        Pol_Chi=lp.Pol_Chi, Pol_delta=lp.Pol_delta,
                        slitAcceptedAngle=pp.slit_angle,
                        mcpPixels={'angle': self.selected_measurement.mcp_pixels, 'Ek': self.selected_measurement.mcp_pixels}
                    )
                    arpes_inst.gen_Rmatrix()
                    arpes_inst.gen_Tmatrix()

                    # Fixed emission at AA=90°
                    if lp.slit == 'x':
                        KKx = kmag * np.cos(np.radians(90))
                        KKy = kmag * np.sin(np.radians(90))
                    else:
                        KKx = kmag * np.cos(np.radians(90))
                        KKy = kmag * np.sin(np.radians(90))
                    KKz = 0

                    K_sample = arpes_inst.T @ np.array([KKx, KKy, KKz])

                    for a in AA:
                        if lp.slit == 'x':
                            kx = kmag * np.cos(a)
                            ky = kmag * np.sin(a)
                            kz = 0
                        else:
                            kx = 0
                            ky = kmag * np.sin(a)
                            kz = kmag * np.cos(a)

                        K_lab = np.array([kx, ky, kz])
                        K_s = arpes_inst.T @ K_lab
                        Kx_list.append(K_s[0])
                        Ky_list.append(K_s[1])
                        Kz_list.append(K_s[2])

                Kx = np.array(Kx_list)
                Ky = np.array(Ky_list)
                Kz = np.array(Kz_list)
        else:
            # user_defined_range mode - use external data or manual K-range
            ext = measurement.external_params

            if ext.data_mode == "vasp_pband":
                # Load from VASP PBAND file using Clotho
                from clotho import Clotho
                clo = Clotho(hv=hv)
                clo.Read_VASP_PBAND(ext.vasp_pband_file, ext.vasp_atom_n)
                Kx = clo.Kx
                Ky = clo.Ky
                Kz = clo.Kz
                self.current_orbital_components = clo.initialState_OrbitalComponents
                self.current_orbital_basis = clo.OrbitalBasis
                Kx_grid = None
                Ky_grid = None
                Kz_grid = None
            elif ext.data_mode == "direct_kxkykzk":
                # Load Kx,Ky,Kz and orbital data from external files
                Kx, Ky, Kz = self._load_kxkykz_file(ext.kxkykz_file, ext.kxkykz_format)
                if ext.orbital_vector_file:
                    orbital_data = self._load_orbital_vector_file(ext.orbital_vector_file, ext.orbital_vector_format)
                    self.current_orbital_components = self._parse_orbital_components(orbital_data, ext.custom_basis_order)
                if ext.orbital_basis_file:
                    self.current_orbital_basis = self._load_orbital_basis_file(ext.orbital_basis_file)
                else:
                    self.current_orbital_basis = None
                Kx_grid = None
                Ky_grid = None
                Kz_grid = None
            elif ext.data_mode == "kxky_energy":
                # Load Kx,Ky,Eb (and optional Intensity) from single file, calculate Kz via energy conservation
                result = self._load_kxkyeb_file(ext.kxkyeb_file, ext.kxkyeb_format, ext.has_intensity)
                if ext.has_intensity:
                    Kx, Ky, Eb_data, intensity_data = result
                    self.current_intensity = intensity_data
                else:
                    Kx, Ky, Eb_data = result
                    self.current_intensity = None
                Kz = self._calc_kz_from_energy(Kx, Ky, Eb_data, hv, work_func)
                # Load orbital data if provided
                if ext.kxkyeb_orbital_vector_file:
                    orbital_data = self._load_orbital_vector_file(ext.kxkyeb_orbital_vector_file, ext.kxkyeb_format)
                    self.current_orbital_components = self._parse_orbital_components(orbital_data, ext.custom_basis_order)
                else:
                    self.current_orbital_components = None
                if ext.kxkyeb_orbital_basis_file:
                    self.current_orbital_basis = self._load_orbital_basis_file(ext.kxkyeb_orbital_basis_file)
                else:
                    self.current_orbital_basis = None
                Kx_grid = None
                Ky_grid = None
                Kz_grid = None
            else:
                # Manual K-range input (data_mode == "none")
                kx_min, kx_max = pp.angle_start, pp.angle_end
                ky_min, ky_max = pp.deflect_start, pp.deflect_end
                kx_step = pp.angle_step if pp.angle_step > 0 else 0.05
                ky_step = pp.deflect_step if pp.deflect_step > 0 else 0.05

                kx_range = np.arange(kx_min, kx_max + kx_step, kx_step)
                ky_range = np.arange(ky_min, ky_max + ky_step, ky_step)
                Kx_grid, Ky_grid = np.meshgrid(kx_range, ky_range)

                # Kz = sqrt(Kmax^2 - Kx^2 - Ky^2) for given Eb
                Kmax = kmag
                Kmag_sq = Kx_grid**2 + Ky_grid**2
                Kz_grid_sq = Kmax**2 - Kmag_sq
                Kz_grid_sq = np.clip(Kz_grid_sq, 0, None)
                Kz_grid = np.sqrt(Kz_grid_sq)

                Kx = Kx_grid.flatten()
                Ky = Ky_grid.flatten()
                Kz = Kz_grid.flatten()
                self.current_orbital_components = None
                self.current_orbital_basis = None

        # Reshape to grid
        n_angle = self.selected_measurement.mcp_pixels
        if measurement.mapping_type == 'deflector' and lp.slit == 'xy':
            # slit='xy' is already reshaped in the generation code above, skip reshape
            pass
        elif measurement.mapping_type == 'user_defined_range':
            # For user_defined_range mode: keep Kx as 1D for calculation
            pass  # No reshape, keep as 1D for matrix element calculation
        elif measurement.mapping_type == 'deflector':
            # Deflector with slit='x' or slit='y' - already reshaped in the generation code above
            pass
        else:
            # Mechanical mode
            n_perp = len(np.arange(pp.angle_start, pp.angle_end + pp.angle_step/2, pp.angle_step))
            if n_perp > 0 and len(Kx) > 0:
                new_shape = (n_perp, n_angle)
                if len(Kx) == n_perp * n_angle:
                    Kx = Kx.reshape(new_shape)
                    Ky = Ky.reshape(new_shape)
                    Kz = Kz.reshape(new_shape)

        self.current_Kx = Kx
        self.current_Ky = Ky
        self.current_Kz = Kz
        self.current_E = np.full_like(Kx, Eb_display) if hasattr(Kx, 'shape') else None

        # Ensure Kx_grid, Ky_grid, Kz_grid are 2D mesh for all modes
        Kz_grid = None
        if measurement.mapping_type == 'mechanical':
            Kx_grid = Kx
            Ky_grid = Ky
            Kz_grid = Kz
        elif measurement.mapping_type == 'user_defined_range':
            Kz_grid = np.sqrt(np.maximum(kmag**2 - Kx_grid**2 - Ky_grid**2, 0))

        return Kx, Ky, Kz, Kx_grid, Ky_grid, Kz_grid

    def _generate_a_vec_grid(self, measurement: Measurement) -> np.ndarray:
        """
        Generate A polarization vector grid for mechanical mode.

        For mechanical mode, different sample rotation angles (theta/phi)
        correspond to different light propagation directions, thus different
        A vectors in sample frame.

        Args:
            measurement: Measurement object

        Returns:
            A_vec_grid: shape (n_perp_angle, n_angle, 3) for mechanical mode
                       None for other modes (use constant A vector)
        """
        lp = measurement.light_params
        pp = measurement.params

        if measurement.mapping_type != 'mechanical':
            return None

        # Get angle ranges
        angle_start = pp.angle_start
        angle_end = pp.angle_end
        angle_step = pp.angle_step
        perp_angles = np.arange(angle_start, angle_end + angle_step/2, angle_step)

        n_angle = measurement.mcp_pixels
        n_perp = len(perp_angles)

        # Initialize A_vec_grid
        A_vec_grid = np.zeros((n_perp, n_angle, 3))

        from module_guis.arpes import arpes as ArpesClass

        for i, perp_angle in enumerate(perp_angles):
            # Compute sample rotation for this angle
            if lp.slit == 'x':
                theta = lp.theta + perp_angle
                phi = lp.phi
            else:
                theta = lp.theta
                phi = lp.phi + perp_angle

            # Create arpes instance to get A vector at this sample rotation
            arpes_inst = ArpesClass(
                hv=lp.hv,
                light_azimuth=lp.light_azimuth,
                light_elevation=lp.light_elevation,
                light_roll=lp.light_roll,
                slit=lp.slit,
                omega=lp.omega, theta=theta, phi=phi,
                light_polType=lp.light_polType,
                Pol_Chi=lp.Pol_Chi, Pol_delta=lp.Pol_delta
            )
            arpes_inst.gen_Rmatrix()
            arpes_inst.gen_Tmatrix()

            # Get A vector in sample frame (constant for all AA at this perp_angle)
            A_vec = arpes_inst.light_PolVec_sample

            # Fill all AA positions with same A vector
            A_vec_grid[i, :, :] = A_vec

        return A_vec_grid

    def _update_polarization_preview(self) -> None:
        """Update the polarization preview plot using arpes.py drawing method."""
        self.preview_ax.clear()

        if self.selected_measurement is None:
            # Draw default coordinate axes
            origins = np.zeros((3, 3))
            basis_vectors = np.eye(3)
            self.preview_ax.quiver(*list(origins.T), *list(basis_vectors), color='k', length=0.5, normalize=True)
            self.preview_ax.set_xlim([-1, 1])
            self.preview_ax.set_ylim([-1, 1])
            self.preview_ax.set_zlim([-1, 1])
            self.preview_ax.set_xlabel('X')
            self.preview_ax.set_ylabel('Y')
            self.preview_ax.set_zlabel('Z')
            self.preview_ax.set_title('No Measurement Selected')
            self.pol_label.config(text="Polarization: --")
        else:
            lp = self.selected_measurement.light_params

            # Create arpes instance to get proper light vectors (same as 3D playground)
            from module_guis.arpes import arpes as ArpesClass
            arpes_inst = ArpesClass(
                hv=lp.hv,
                light_azimuth=lp.light_azimuth,
                light_elevation=lp.light_elevation,
                light_roll=lp.light_roll,
                slit=lp.slit,
                omega=lp.omega, theta=lp.theta, phi=lp.phi,
                light_polType=lp.light_polType,
                Pol_Chi=lp.Pol_Chi, Pol_delta=lp.Pol_delta
            )
            arpes_inst.gen_Rmatrix()
            arpes_inst.gen_Tmatrix()

            # Draw coordinate axes (sample frame basis vectors)
            origins = np.zeros((3, 3))
            basis_vectors = np.eye(3)
            self.preview_ax.quiver(*list(origins.T), *list(basis_vectors), color='gray', length=0.5, normalize=True)

            # Get light propagation and polarization vectors in sample frame
            PropDir = arpes_inst.light_PropDir_sample
            PolVec = arpes_inst.light_PolVec_sample

            # Draw light propagation direction (purple arrow) - pointing toward sample
            self.preview_ax.quiver(*list(-PropDir), *list(PropDir), color='purple', length=0.9, normalize=True, label='Light Propagation')

            # Draw wave visualization with polarization vectors (orange)
            waveLength_visual = arpes_inst.wavelength * 2e-4
            for r in np.linspace(0, waveLength_visual, 18):
                k = 2 * np.pi / waveLength_visual
                spacePhase = k * r
                Pr = np.real(np.exp(1j * spacePhase) * PolVec)
                if arpes_inst.light_polType in ["UP", "Iso"]:
                    Pr_norm = 1
                else:
                    Pr_norm = np.linalg.norm(Pr)
                self.preview_ax.quiver(*list((r-1) * PropDir), *list(Pr), color='orange', length=waveLength_visual*Pr_norm, normalize=True, alpha=0.6)

            # Text label with polarization info
            self.preview_ax.text(*list(-PropDir*1.1), f'{lp.light_polType} Light\nhv = {lp.hv}eV', color='purple')

            self.preview_ax.set_xlim([-1, 1])
            self.preview_ax.set_ylim([-1, 1])
            self.preview_ax.set_zlim([-1, 1])
            self.preview_ax.set_xlabel("X'")
            self.preview_ax.set_ylabel("Y'")
            self.preview_ax.set_zlabel("Z'")
            self.preview_ax.set_title('Sample Frame - Light Geometry')
            self.pol_label.config(text=f"Polarization: {lp.light_polType} | Az: {lp.light_azimuth}° El: {lp.light_elevation}°")

        self.preview_canvas.draw_idle()

    def _run_calculation(self) -> None:
        """Run Orbital-Only Matrix Element calculation."""
        if self.selected_measurement is None:
            messagebox.showwarning("No Selection", "Select a measurement first")
            return

        try:
            self.progress_var.set(10)
            self.progress_label.config(text="Generating K-space grid...")
            self.parent.update_idletasks()

            # Generate K-space from measurement
            display_mode = self.display_mode_var.get()
            Eb = self.eb_var.get() if display_mode == "kxky" else None
            Kx, Ky, Kz, Kx_grid, Ky_grid, Kz_grid = self._generate_kspace_from_measurement(
                self.selected_measurement, Eb=Eb
            )

            # Generate A_vec_grid for mechanical mode
            A_vec_grid = self._generate_a_vec_grid(self.selected_measurement)

            # Store grids for KxKy display mode
            self.Kx_grid = Kx_grid
            self.Ky_grid = Ky_grid

            self.progress_var.set(30)
            self.progress_label.config(text="Loading matrix element class...")
            self.parent.update_idletasks()

            # Import and create MatrixElement
            from module_guis.matrixElement import MatrixElement

            lp = self.selected_measurement.light_params
            pp = self.selected_measurement.params

            me = MatrixElement(
                hv=lp.hv,
                light_azimuth=lp.light_azimuth,
                light_elevation=lp.light_elevation,
                light_roll=lp.light_roll,
                light_polType=lp.light_polType,
                Pol_Chi=lp.Pol_Chi,
                Pol_delta=lp.Pol_delta,
                slit=lp.slit,
                omega=lp.omega,
                theta=lp.theta,
                phi=lp.phi,
                work_func=pp.work_func,
                slitAcceptedAngle=pp.slit_angle,
                mcpPixels={'angle': self.selected_measurement.mcp_pixels, 'Ek': self.selected_measurement.mcp_pixels}
            )

            # Set A_vec_grid for mechanical mode (None for other modes)
            me.A_vec_grid = A_vec_grid

            self.progress_var.set(50)
            self.progress_label.config(text="Calculating polarization term...")
            self.parent.update_idletasks()

            # Set K-space in matrix element
            me.Kx = Kx
            me.Ky = Ky
            me.Kz = Kz
            me.Kxyz = np.array([Kx.flatten(), Ky.flatten(), Kz.flatten()])

            # Calculate based on orbital mode
            if self.orbital_mode == "single":
                n = self.n_var.get()
                l = self.l_var.get()
                m = self.m_var.get()

                # Recalculate terms with correct K values
                me.Calc_PolarizationTerm()
                me.Calc_OrbitalTerm(n, l, m)
                PolTerm = me.PolTerm
                OrbitalTerm = me.OrbitalTerm
            else:
                # External mode
                if self.orbital_components is None:
                    messagebox.showwarning("No Data", "Load external orbital data first")
                    return

                # Validate shape
                kspace_shape = Kx.shape
                if not self._validate_orbital_shape(self.orbital_components.shape, kspace_shape):
                    messagebox.showerror("Shape Mismatch",
                                        f"Orbital shape {self.orbital_components.shape} "
                                        f"doesn't match K-space shape {kspace_shape}")
                    return

                OrbitalTerm = self.orbital_components.flatten()
                OrbitalTerm = OrbitalTerm.reshape(*Kx.shape)
                me.Calc_PolarizationTerm()
                PolTerm = me.PolTerm

            self.progress_var.set(85)
            self.progress_label.config(text="Computing matrix elements...")
            self.parent.update_idletasks()

            # Calculate matrix element
            if isinstance(PolTerm, np.ndarray):
                MatrixElements = PolTerm * OrbitalTerm
            else:
                # PolTerm might be a scalar
                MatrixElements = PolTerm * OrbitalTerm

            self.matrix_element_result = MatrixElements

            self.progress_var.set(95)
            self.progress_label.config(text="Caching M(k, Eb) to disk...")
            self.parent.update_idletasks()

            # Persist the M result to disk so the Step-2 intensity
            # simulation can read it back without re-running the heavy
            # matrix-element computation.
            try:
                cache_path = m_cache_path_for(self.selected_measurement.id)
                Eb_used = float(Eb) if Eb is not None else 0.0
                write_m_cache(
                    cache_path,
                    Eb_list=[Eb_used],
                    M_map={Eb_used: MatrixElements},
                    Kx_map={Eb_used: Kx},
                    Ky_map={Eb_used: Ky},
                    Kz_map={Eb_used: Kz},
                    extra={
                        "Kx_grid": self.Kx_grid if self.Kx_grid is not None else np.array([]),
                        "Ky_grid": self.Ky_grid if self.Ky_grid is not None else np.array([]),
                        "display_mode": display_mode,
                        "orbital_mode": self.orbital_mode,
                    },
                )
                self.selected_measurement.m_cache_path = cache_path
                self._m_cache_status_var.set(
                    f"M cache: Measurement_{self.selected_measurement.id:03d}_M.npz "
                    f"(Eb={Eb_used:.3f} eV)"
                )
            except Exception as cache_err:
                # Caching failure must not break the simulation.
                self._m_cache_status_var.set(f"M cache: FAILED ({cache_err})")

            self.progress_var.set(98)
            self.progress_label.config(text="Displaying results...")
            self.parent.update_idletasks()

            # Display results
            self._display_results(MatrixElements)

            # Mark measurement as simulated
            self.selected_measurement.is_simulated = True
            self.selected_measurement.simulation_result = "matrix_element_computed"
            self._save_measurements()
            self._refresh_list()

            self.progress_var.set(100)
            self.progress_label.config(text="Complete!")
            self.parent.update_idletasks()

        except Exception as e:
            messagebox.showerror("Calculation Error", str(e))
            self.progress_label.config(text=f"Error: {e}")
            raise

    def _run_full_calculation(self) -> None:
        """Run calculation over full Eb range, store all results."""
        if self.selected_measurement is None:
            messagebox.showwarning("No Selection", "Select a measurement first")
            return

        if self.orbital_mode != "single":
            messagebox.showwarning("Full Calculation", "Full Eb range calculation only supports single orbital mode")
            return

        try:
            pp = self.selected_measurement.params
            Eb_start = pp.Eb_start
            Eb_end = pp.Eb_end
            Eb_step = pp.Eb_step

            # Generate Eb list
            Eb_list = np.arange(Eb_start, Eb_end + Eb_step/2, Eb_step)
            n_Eb = len(Eb_list)

            if n_Eb == 0:
                messagebox.showwarning("Empty Range", "No Eb values in the specified range")
                return

            # Clear previous results
            self.result_2d_ax.clear()
            self.result_2d_ax.set_title('Full Eb Calculation (Processing...)')
            self.result_2d_canvas.draw_idle()

            self.progress_var.set(0)
            self.progress_label.config(text=f"Processing 0/{n_Eb} Eb values...")
            self.parent.update_idletasks()

            from module_guis.matrixElement import MatrixElement
            lp = self.selected_measurement.light_params
            n = self.n_var.get()
            l = self.l_var.get()
            m = self.m_var.get()

            results = {}
            M_map = {}
            Kx_map = {}
            Ky_map = {}
            Kz_map = {}
            Kx_grid_full = None
            Ky_grid_full = None
            A_vec_grid = self._generate_a_vec_grid(self.selected_measurement)

            for i, Eb in enumerate(Eb_list):
                # Generate K-space at this Eb
                Kx, Ky, Kz, Kx_grid, Ky_grid, Kz_grid = self._generate_kspace_from_measurement(
                    self.selected_measurement, Eb=Eb
                )

                if Kx_grid_full is None:
                    Kx_grid_full = Kx_grid
                    Ky_grid_full = Ky_grid

                # Create MatrixElement
                me = MatrixElement(
                    hv=lp.hv,
                    light_azimuth=lp.light_azimuth,
                    light_elevation=lp.light_elevation,
                    light_roll=lp.light_roll,
                    light_polType=lp.light_polType,
                    Pol_Chi=lp.Pol_Chi,
                    Pol_delta=lp.Pol_delta,
                    slit=lp.slit,
                    omega=lp.omega,
                    theta=lp.theta,
                    phi=lp.phi,
                    work_func=pp.work_func,
                    slitAcceptedAngle=pp.slit_angle,
                    mcpPixels={'angle': self.selected_measurement.mcp_pixels, 'Ek': self.selected_measurement.mcp_pixels}
                )

                # Set A_vec_grid for mechanical mode
                me.A_vec_grid = A_vec_grid

                me.Kx = Kx
                me.Ky = Ky
                me.Kz = Kz
                me.Kxyz = np.array([Kx.flatten(), Ky.flatten(), Kz.flatten()])

                me.Calc_PolarizationTerm()
                me.Calc_OrbitalTerm(n, l, m)

                MatrixElements = me.PolTerm * me.OrbitalTerm
                results[Eb] = MatrixElements
                M_map[Eb] = MatrixElements
                Kx_map[Eb] = Kx
                Ky_map[Eb] = Ky
                Kz_map[Eb] = Kz

                # Update progress
                progress = (i + 1) / n_Eb * 100
                self.progress_var.set(progress)
                self.progress_label.config(text=f"Processing {i+1}/{n_Eb} Eb={Eb:.3f} eV...")
                self.parent.update_idletasks()

            # Store results
            self.full_calculation_results = results
            self.full_calculation_Eb_list = Eb_list
            self.current_eb_index = 0
            self.Kx_grid = Kx_grid_full
            self.Ky_grid = Ky_grid_full

            # Show first Eb result
            first_Eb = Eb_list[0]
            self._display_full_result_at_eb(first_Eb)

            # ------------------------------------------------------------------
            # Persist the full M map to disk so the Step-2 intensity
            # simulation can read it back without re-running the heavy
            # matrix-element computation.
            # ------------------------------------------------------------------
            try:
                cache_path = m_cache_path_for(self.selected_measurement.id)
                write_m_cache(
                    cache_path,
                    Eb_list=Eb_list,
                    M_map=M_map,
                    Kx_map=Kx_map,
                    Ky_map=Ky_map,
                    Kz_map=Kz_map,
                    extra={
                        "Kx_grid": Kx_grid_full if Kx_grid_full is not None else np.array([]),
                        "Ky_grid": Ky_grid_full if Ky_grid_full is not None else np.array([]),
                        "orbital_mode": self.orbital_mode,
                    },
                )
                self.selected_measurement.m_cache_path = cache_path
                self._m_cache_status_var.set(
                    f"M cache: Measurement_{self.selected_measurement.id:03d}_M.npz "
                    f"({len(Eb_list)} Eb values)"
                )
            except Exception as cache_err:
                # Caching failure must not break the simulation.
                self._m_cache_status_var.set(f"M cache: FAILED ({cache_err})")

            self.progress_var.set(100)
            self.progress_label.config(text=f"Complete! {n_Eb} Eb values processed")
            self.parent.update_idletasks()

            # Mark measurement as simulated
            self.selected_measurement.is_simulated = True
            self.selected_measurement.simulation_result = "matrix_element_full_computed"
            self._save_measurements()
            self._refresh_list()

        except Exception as e:
            messagebox.showerror("Full Calculation Error", str(e))
            self.progress_label.config(text=f"Error: {e}")
            raise

    def _display_full_result_at_eb(self, Eb) -> None:
        """Display matrix element result at specific Eb from full calculation."""
        if self.full_calculation_results is None or Eb not in self.full_calculation_results:
            return

        matrix_elements = self.full_calculation_results[Eb]
        title = f'Matrix Element (Eb={Eb:.3f} eV)'
        self._display_results(matrix_elements, title=title)

    def _run_cd_calculation(self) -> None:
        """Calculate CD = (CL - CR) / (CL + CR)."""
        if self.selected_measurement is None:
            messagebox.showwarning("No Selection", "Select a measurement first")
            return

        if self.orbital_mode != "single":
            messagebox.showwarning("CD Calculation", "CD calculation only supports single orbital mode")
            return

        try:
            self.progress_var.set(10)
            self.progress_label.config(text="Generating K-space grid...")
            self.parent.update_idletasks()

            Kx, Ky, Kz, _, _, _ = self._generate_kspace_from_measurement(self.selected_measurement)
            A_vec_grid = self._generate_a_vec_grid(self.selected_measurement)

            self.progress_var.set(20)
            self.progress_label.config(text="Calculating with CR polarization...")
            self.parent.update_idletasks()

            from module_guis.matrixElement import MatrixElement

            lp = self.selected_measurement.light_params
            pp = self.selected_measurement.params
            n = self.n_var.get()
            l = self.l_var.get()
            m = self.m_var.get()

            # Calculate with CR polarization
            me_cr = MatrixElement(
                hv=lp.hv, light_azimuth=lp.light_azimuth,
                light_elevation=lp.light_elevation, light_roll=lp.light_roll,
                light_polType='CR', Pol_Chi=lp.Pol_Chi, Pol_delta=lp.Pol_delta,
                slit=lp.slit, omega=lp.omega, theta=lp.theta, phi=lp.phi,
                work_func=pp.work_func, slitAcceptedAngle=pp.slit_angle,
                mcpPixels={'angle': self.selected_measurement.mcp_pixels, 'Ek': self.selected_measurement.mcp_pixels}
            )
            me_cr.A_vec_grid = A_vec_grid
            me_cr.Kx = Kx
            me_cr.Ky = Ky
            me_cr.Kz = Kz
            me_cr.Kxyz = np.array([Kx.flatten(), Ky.flatten(), Kz.flatten()])
            me_cr.Calc_PolarizationTerm()
            me_cr.Calc_OrbitalTerm(n, l, m)
            me_cr.Calc_MatrixElement()
            CR = np.abs(me_cr.MatrixElements)

            self.progress_var.set(50)
            self.progress_label.config(text="Calculating with CL polarization...")
            self.parent.update_idletasks()

            # Calculate with CL polarization
            me_cl = MatrixElement(
                hv=lp.hv, light_azimuth=lp.light_azimuth,
                light_elevation=lp.light_elevation, light_roll=lp.light_roll,
                light_polType='CL', Pol_Chi=lp.Pol_Chi, Pol_delta=lp.Pol_delta,
                slit=lp.slit, omega=lp.omega, theta=lp.theta, phi=lp.phi,
                work_func=pp.work_func, slitAcceptedAngle=pp.slit_angle,
                mcpPixels={'angle': self.selected_measurement.mcp_pixels, 'Ek': self.selected_measurement.mcp_pixels}
            )
            me_cl.A_vec_grid = A_vec_grid
            me_cl.Kx = Kx
            me_cl.Ky = Ky
            me_cl.Kz = Kz
            me_cl.Kxyz = np.array([Kx.flatten(), Ky.flatten(), Kz.flatten()])
            me_cl.Calc_PolarizationTerm()
            me_cl.Calc_OrbitalTerm(n, l, m)
            me_cl.Calc_MatrixElement()
            CL = np.abs(me_cl.MatrixElements)

            self.progress_var.set(80)
            self.progress_label.config(text="Computing CD signal...")
            self.parent.update_idletasks()

            # Calculate CD signal
            denominator = CL + CR
            # Avoid division by zero
            denominator = np.where(denominator == 0, 1e-10, denominator)
            CD = (CL - CR) / denominator

            self.cd_result = CD

            self.progress_var.set(95)
            self.progress_label.config(text="Displaying CD results...")
            self.parent.update_idletasks()

            # Display CD results
            self._display_cd_results(CD, x_data=self.Kx_grid, y_data=self.Ky_grid)

            self.progress_var.set(100)
            self.progress_label.config(text="CD Calculation Complete!")
            self.parent.update_idletasks()

        except Exception as e:
            messagebox.showerror("CD Calculation Error", str(e))
            self.progress_label.config(text=f"Error: {e}")
            raise

    def _display_results(self, matrix_elements, title=None) -> None:
        """Display matrix element results in 2D heatmap and 3D surface."""
        display_mode = self.display_mode_var.get()

        # Determine axis labels based on slit type and display mode
        if display_mode == "kxky" and self.Kx_grid is not None and self.Ky_grid is not None:
            xlabel = 'Kx (Å⁻¹)'
            ylabel = 'Ky (Å⁻¹)'
            # Apply same data_shape detection for kxky mode
            if self.selected_measurement and len(matrix_elements.shape) == 1:
                data_shape = self.selected_measurement.get_data_shape()
                if data_shape and len(data_shape) == 2:
                    n_ky, n_kx = data_shape
                    expected_len = n_ky * n_kx
                    if len(matrix_elements) == expected_len:
                        matrix_elements = matrix_elements.reshape(n_ky, n_kx)
            x_data = self.Kx_grid
            y_data = self.Ky_grid
            use_kxky = True
        else:
            if self.selected_measurement:
                mapping_type = self.selected_measurement.mapping_type
            else:
                mapping_type = 'mechanical'

            # Default axis labels based on mapping type
            if self.selected_measurement and self.selected_measurement.mode == 'user_defined_range':
                xlabel = 'Kx (Å⁻¹)'
                ylabel = 'Ky (Å⁻¹)'
            elif mapping_type == 'deflector':
                xlabel = 'Emission Angle AA (deg)'
                ylabel = 'Deflect Angle (deg)'
            else:
                xlabel = 'Emission Angle AA (deg)'
                ylabel = 'Sample Rotation Angle (deg)'

            # Apply data_shape detection to ALL cases when data is 1D
            if self.selected_measurement and len(matrix_elements.shape) == 1:
                data_shape = self.selected_measurement.get_data_shape()
                if data_shape and len(data_shape) == 2:
                    n_ky, n_kx = data_shape
                    expected_len = n_ky * n_kx
                    if len(matrix_elements) == expected_len:
                        matrix_elements = matrix_elements.reshape(n_ky, n_kx)
                        # Use Kx_grid extent for proper axis scaling
                        if self.Kx_grid is not None and self.Ky_grid is not None:
                            x_data = self.Kx_grid
                            y_data = self.Ky_grid
                            use_kxky = True
                        else:
                            use_kxky = False
                    else:
                        use_kxky = False
                else:
                    use_kxky = False
            else:
                use_kxky = False

        # Create new 2D figure to avoid colorbar accumulation
        for widget in self.result_2d_frame.winfo_children():
            widget.destroy()

        self.result_2d_fig = Figure(figsize=(5, 4), dpi=80)
        self.result_2d_ax = self.result_2d_fig.add_subplot(111)
        self.result_2d_canvas = FigureCanvasTkAgg(self.result_2d_fig, master=self.result_2d_frame)
        self.result_2d_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        if len(matrix_elements.shape) == 2:
            if use_kxky and x_data is not None and y_data is not None:
                # Check if coordinate grids match data shape
                if x_data.shape == matrix_elements.shape and y_data.shape == matrix_elements.shape:
                    # Same shape: use as cell centers with gouraud shading
                    im = self.result_2d_ax.pcolormesh(x_data, y_data, np.abs(matrix_elements),
                                                       cmap='viridis', shading='gouraud')
                elif x_data.shape[0] == matrix_elements.shape[0] + 1 and x_data.shape[1] == matrix_elements.shape[1] + 1:
                    # Edge case: X, Y are cell edges, C is cell centers
                    im = self.result_2d_ax.pcolormesh(x_data, y_data, np.abs(matrix_elements),
                                                       cmap='viridis', shading='flat')
                else:
                    # Dimension mismatch: fall back to meshgrid
                    X, Y = np.meshgrid(np.arange(matrix_elements.shape[1]), np.arange(matrix_elements.shape[0]))
                    im = self.result_2d_ax.pcolormesh(X, Y, np.abs(matrix_elements), cmap='viridis', shading='gouraud')
            else:
                # Use pcolormesh with meshgrid for proper coordinate mapping
                X, Y = np.meshgrid(np.arange(matrix_elements.shape[1]), np.arange(matrix_elements.shape[0]))
                im = self.result_2d_ax.pcolormesh(X, Y, np.abs(matrix_elements), cmap='viridis', shading='gouraud')
            self.result_2d_ax.set_xlabel(xlabel)
            self.result_2d_ax.set_ylabel(ylabel)
            self.result_2d_fig.colorbar(im, ax=self.result_2d_ax, label='|MatrixElement|')
        else:
            self.result_2d_ax.plot(np.abs(matrix_elements.flatten()), 'b-')
            self.result_2d_ax.set_xlabel('Data Index')
            self.result_2d_ax.set_ylabel('|MatrixElement|')
            self.result_2d_ax.grid(True, alpha=0.3)

        self.result_2d_ax.set_title(title or 'Matrix Element Magnitude')
        self.result_2d_canvas.draw_idle()

        # Create new 3D figure to avoid colorbar accumulation
        for widget in self.result_3d_frame.winfo_children():
            widget.destroy()

        self.result_3d_fig = Figure(figsize=(5, 4), dpi=80)
        self.result_3d_ax = self.result_3d_fig.add_subplot(111, projection='3d')
        self.result_3d_canvas = FigureCanvasTkAgg(self.result_3d_fig, master=self.result_3d_frame)
        self.result_3d_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        if len(matrix_elements.shape) == 2:
            if use_kxky:
                X, Y = x_data, y_data
            else:
                X, Y = np.meshgrid(np.arange(matrix_elements.shape[1]), np.arange(matrix_elements.shape[0]))
            Z = np.abs(matrix_elements)

            surf = self.result_3d_ax.plot_surface(X, Y, Z, cmap='viridis', alpha=0.8)
            self.result_3d_ax.set_xlabel(xlabel)
            self.result_3d_ax.set_ylabel(ylabel)
            self.result_3d_ax.set_zlabel('|ME|')
            self.result_3d_fig.colorbar(surf, ax=self.result_3d_ax, shrink=0.5, label='|MatrixElement|')
        else:
            x = np.arange(len(matrix_elements.flatten()))
            z = np.abs(matrix_elements.flatten())
            self.result_3d_ax.plot(x, np.zeros_like(x), z, 'b-')
            self.result_3d_ax.set_xlabel('Index')
            self.result_3d_ax.set_ylabel('')
            self.result_3d_ax.set_zlabel('|ME|')

        self.result_3d_ax.set_title(title or 'Matrix Element 3D Surface')
        self.result_3d_canvas.draw_idle()

    def _display_cd_results(self, cd, x_data=None, y_data=None) -> None:
        """Display CD signal results."""
        # Apply data_shape detection for 1D CD data (same logic as _display_results)
        if self.selected_measurement and len(cd.shape) == 1:
            data_shape = self.selected_measurement.get_data_shape()
            if data_shape and len(data_shape) == 2:
                n_ky, n_kx = data_shape
                expected_len = n_ky * n_kx
                if len(cd) == expected_len:
                    cd = cd.reshape(n_ky, n_kx)

        # Determine if we have proper kxky coordinate data that matches cd shape
        use_kxky = (x_data is not None and y_data is not None and len(cd.shape) == 2 and
                    x_data.shape == cd.shape and y_data.shape == cd.shape)

        # Create CD result frame if it doesn't exist
        if not hasattr(self, 'cd_result_frame') or not self.cd_result_frame.winfo_ismapped():
            # Create a new toplevel window for CD results
            cd_window = tk.Toplevel(self.parent)
            cd_window.title("CD Signal Result")
            cd_window.geometry("600x500")

            cd_frame = tk.Frame(cd_window)
            cd_frame.pack(fill=tk.BOTH, expand=True)

            self.cd_fig = Figure(figsize=(6, 5), dpi=100)
            self.cd_ax = self.cd_fig.add_subplot(111)
            self.cd_canvas = FigureCanvasTkAgg(self.cd_fig, master=cd_frame)
            self.cd_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

            self.cd_ax.clear()
            if len(cd.shape) == 2:
                if use_kxky:
                    # Use pcolormesh with actual Kx_grid, Ky_grid for correct positioning
                    im = self.cd_ax.pcolormesh(x_data, y_data, cd, cmap='RdBu_r',
                                                vmin=-1, vmax=1, shading='gouraud')
                else:
                    # Use pcolormesh with meshgrid for proper coordinate mapping
                    X, Y = np.meshgrid(np.arange(cd.shape[1]), np.arange(cd.shape[0]))
                    im = self.cd_ax.pcolormesh(X, Y, cd, cmap='RdBu_r',
                                                vmin=-1, vmax=1, shading='gouraud')
                self.cd_fig.colorbar(im, ax=self.cd_ax, label='CD Signal')
            else:
                self.cd_ax.plot(cd.flatten(), 'r-')
                self.cd_ax.set_ylabel('CD Signal')
                self.cd_ax.set_xlabel('Index')
                self.cd_ax.set_ylim([-1.1, 1.1])
                self.cd_ax.grid(True, alpha=0.3)

            self.cd_ax.set_title('Circular Dichroism Signal: (CL-CR)/(CL+CR)')
            self.cd_canvas.draw_idle()
        else:
            # Update existing CD plot
            self.cd_ax.clear()
            if len(cd.shape) == 2:
                if use_kxky:
                    # Use pcolormesh with actual Kx_grid, Ky_grid for correct positioning
                    im = self.cd_ax.pcolormesh(x_data, y_data, cd, cmap='RdBu_r',
                                                vmin=-1, vmax=1, shading='gouraud')
                else:
                    # Use pcolormesh with meshgrid for proper coordinate mapping
                    X, Y = np.meshgrid(np.arange(cd.shape[1]), np.arange(cd.shape[0]))
                    im = self.cd_ax.pcolormesh(X, Y, cd, cmap='RdBu_r',
                                                vmin=-1, vmax=1, shading='gouraud')
                self.cd_fig.colorbar(im, ax=self.cd_ax, label='CD Signal')
            else:
                self.cd_ax.plot(cd.flatten(), 'r-')
                self.cd_ax.set_ylabel('CD Signal')
                self.cd_ax.set_xlabel('Index')
                self.cd_ax.set_ylim([-1.1, 1.1])
                self.cd_ax.grid(True, alpha=0.3)

            self.cd_ax.set_title('Circular Dichroism Signal: (CL-CR)/(CL+CR)')
            self.cd_canvas.draw_idle()

    def _save_results(self) -> None:
        """Save calculation results to file."""
        if self.selected_measurement is None:
            messagebox.showwarning("No Selection", "Select a measurement first")
            return

        # Check if we have results to save
        has_me = hasattr(self, 'matrix_element_result') and self.matrix_element_result is not None
        has_cd = hasattr(self, 'cd_result') and self.cd_result is not None
        has_i = self.I_map is not None and self.I_Eb_list is not None

        if not has_me and not has_cd and not has_i:
            messagebox.showwarning("No Results", "Run calculation first")
            return

        # Create save dialog
        save_window = tk.Toplevel(self.parent)
        save_window.title("Save Results")
        save_window.geometry("500x500")

        # Default save path
        default_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'data')
        if not os.path.exists(default_path):
            default_path = os.getcwd()

        # Result type selection
        tk.Label(save_window, text="Save Type:", font=("Arial", 10, "bold")).pack(anchor=tk.W, padx=10, pady=5)
        save_type_var = tk.StringVar(value="ME")
        tk.Radiobutton(save_window, text="Matrix Element (ME)", variable=save_type_var, value="ME").pack(anchor=tk.W, padx=20)
        tk.Radiobutton(save_window, text="Circular Dichroism (CD)", variable=save_type_var, value="CD",
                       state=tk.NORMAL if has_cd else tk.DISABLED).pack(anchor=tk.W, padx=20)
        tk.Radiobutton(save_window, text="ARPES Intensity (I = A^2 * |M|^2)", variable=save_type_var, value="I",
                       state=tk.NORMAL if has_i else tk.DISABLED).pack(anchor=tk.W, padx=20)

        # A-form note (only matters for I)
        a_form_note_var = tk.StringVar(
            value=f"A form: {self.I_A_form or '(none)'}; "
                  f"params length: {len(self.I_A_params) if self.I_A_params is not None else 0}"
        )
        tk.Label(save_window, textvariable=a_form_note_var, font=("Arial", 8), fg="gray").pack(anchor=tk.W, padx=20)

        # Format selection
        tk.Label(save_window, text="Format:", font=("Arial", 10, "bold")).pack(anchor=tk.W, padx=10, pady=5)
        format_var = tk.StringVar(value="npy")
        tk.Radiobutton(save_window, text="NumPy (.npy)", variable=format_var, value="npy").pack(anchor=tk.W, padx=20)
        tk.Radiobutton(save_window, text="Text (.txt)", variable=format_var, value="txt").pack(anchor=tk.W, padx=20)
        tk.Radiobutton(save_window, text="HDF5 (.h5)", variable=format_var, value="hdf5").pack(anchor=tk.W, padx=20)

        # Path selection
        tk.Label(save_window, text="Save Path:", font=("Arial", 10, "bold")).pack(anchor=tk.W, padx=10, pady=5)
        path_frame = tk.Frame(save_window)
        path_frame.pack(fill=tk.X, padx=10)
        path_var = tk.StringVar(value=default_path)
        tk.Entry(path_frame, textvariable=path_var, width=40).pack(side=tk.LEFT, fill=tk.X, expand=True)
        tk.Button(path_frame, text="Browse", command=lambda: path_var.set(filedialog.askdirectory())).pack(side=tk.LEFT)

        # Measurement info
        info_frame = tk.LabelFrame(save_window, text="Measurement Info", font=("Arial", 9, "bold"))
        info_frame.pack(fill=tk.X, padx=10, pady=5)
        m = self.selected_measurement
        n_val = self.n_var.get()
        l_val = self.l_var.get()
        m_val = self.m_var.get()
        info_text = f"Name: {m.name}\nMode: {m.mode}\nMapping: {m.mapping_type}\nSlit: {m.light_params.slit}\nOrbital: n={n_val}, l={l_val}, m={m_val}"
        tk.Label(info_frame, text=info_text, justify=tk.LEFT, font=("Arial", 9)).pack(anchor=tk.W, padx=5, pady=5)

        def do_save():
            save_type = save_type_var.get()
            fmt = format_var.get()
            save_dir = path_var.get()

            if not os.path.exists(save_dir):
                try:
                    os.makedirs(save_dir)
                except Exception as e:
                    messagebox.showerror("Error", f"Cannot create directory: {e}")
                    return

            # Prepare data and kspace grids
            if save_type == "ME":
                data = self.matrix_element_result
            elif save_type == "CD":
                data = self.cd_result
            else:  # "I"
                # I is a 3D object (dict[Eb] -> 2D grid). Stack into a
                # single 3D array (n_eb, n_ky, n_kx) so it round-trips
                # through npy / hdf5 cleanly. Txt format only saves the
                # 2D slice at the first Eb with a header noting the
                # extra axes.
                Eb_arr = np.asarray(self.I_Eb_list, dtype=float)
                first_I = self.I_map[float(Eb_arr[0])]
                if first_I.ndim == 1:
                    data_shape = self.selected_measurement.get_data_shape()
                    if data_shape and len(data_shape) == 2:
                        n_ky, n_kx = data_shape
                        first_I = first_I.reshape(n_ky, n_kx)
                data = np.stack(
                    [self.I_map[float(e)].reshape(first_I.shape)
                     for e in Eb_arr],
                    axis=0,
                )
                I_Kx_first = self.I_Kx_map[float(Eb_arr[0])]
                I_Ky_first = self.I_Ky_map[float(Eb_arr[0])]
                i_extra = {
                    "Eb_list": Eb_arr,
                    "Kx_at_first_Eb": I_Kx_first,
                    "Ky_at_first_Eb": I_Ky_first,
                    "a_form_name": self.I_A_form,
                    "a_params": self.I_A_params,
                }

            # Ensure 2D meshgrid shape (ME / CD only)
            if save_type in ("ME", "CD") and len(data.shape) == 1 and self.Kx_grid is not None:
                data_shape = self.selected_measurement.get_data_shape()
                if data_shape and len(data_shape) == 2:
                    n_ky, n_kx = data_shape
                    if len(data) == n_ky * n_kx:
                        data = data.reshape(n_ky, n_kx)

            # Build filename
            meas_id = m.id
            if save_type == "ME":
                data_name = f"ME_n{n_val}_l{l_val}_m{m_val}"
            elif save_type == "CD":
                data_name = "CD_signal"
            else:
                a_safe = (self.I_A_form or "unknown").replace("/", "_")
                data_name = f"I_{a_safe}"
            filename = f"Measurement_{meas_id:03d}_{data_name}.{fmt}"
            filepath = os.path.join(save_dir, filename)

            try:
                # Save measurement metadata
                meas_dict = m.to_dict()
                meas_dict['orbital_n'] = n_val
                meas_dict['orbital_l'] = l_val
                meas_dict['orbital_m'] = m_val

                if fmt == "npy":
                    # Save as numpy dictionary with meshgrid data
                    save_data = {
                        'data': data,
                        'Kx_grid': self.Kx_grid if self.Kx_grid is not None else np.array([]),
                        'Ky_grid': self.Ky_grid if self.Ky_grid is not None else np.array([]),
                        'Kz_grid': self.Kz_grid if hasattr(self, 'Kz_grid') and self.Kz_grid is not None else np.array([]),
                        'measurement': meas_dict
                    }
                    if save_type == "I":
                        save_data['Eb_list'] = i_extra['Eb_list']
                        save_data['Kx_at_first_Eb'] = i_extra['Kx_at_first_Eb']
                        save_data['Ky_at_first_Eb'] = i_extra['Ky_at_first_Eb']
                        save_data['a_form_name'] = np.array(self.I_A_form or "", dtype=object)
                        save_data['a_params'] = self.I_A_params
                    np.save(filepath, save_data, allow_pickle=True)
                elif fmt == "txt":
                    # Save as text with header
                    header = f"# Clotho Save File\n"
                    header += f"# Measurement: {m.name} (ID: {m.id})\n"
                    header += f"# Mode: {m.mode}, Mapping: {m.mapping_type}, Slit: {m.light_params.slit}\n"
                    header += f"# Orbital: n={n_val}, l={l_val}, m={m_val}\n"
                    header += f"# Data shape: {data.shape}\n"
                    header += f"# Kx_grid shape: {self.Kx_grid.shape if self.Kx_grid is not None else 'N/A'}\n"
                    header += f"# Ky_grid shape: {self.Ky_grid.shape if self.Ky_grid is not None else 'N/A'}\n"
                    header += f"# Kz_grid shape: {self.Kz_grid.shape if hasattr(self, 'Kz_grid') and self.Kz_grid is not None else 'N/A'}\n"
                    if save_type == "I":
                        header += f"# A form: {self.I_A_form}\n"
                        header += f"# A params: {list(self.I_A_params) if self.I_A_params is not None else []}\n"
                        header += f"# Eb_list: {list(i_extra['Eb_list'])}\n"
                        header += f"# I is 3D (n_eb, n_ky, n_kx); only the first Eb slice is written to txt\n"
                        data = data[0]
                    np.savetxt(filepath, data, header=header, comments='')
                elif fmt == "hdf5":
                    import h5py
                    with h5py.File(filepath, 'w') as f:
                        ds_name = 'I_intensity' if save_type == "I" else 'ME_intensity'
                        f.create_dataset(ds_name, data=data)
                        if self.Kx_grid is not None:
                            f.create_dataset('Kx_grid', data=self.Kx_grid)
                        if self.Ky_grid is not None:
                            f.create_dataset('Ky_grid', data=self.Ky_grid)
                        if hasattr(self, 'Kz_grid') and self.Kz_grid is not None:
                            f.create_dataset('Kz_grid', data=self.Kz_grid)
                        if save_type == "I":
                            f.create_dataset('Eb_list', data=i_extra['Eb_list'])
                            f.attrs['a_form_name'] = self.I_A_form or ""
                            f.attrs['a_params'] = np.asarray(self.I_A_params, dtype=float)
                        # Save measurement metadata as attributes
                        for key, val in meas_dict.items():
                            if isinstance(val, (str, int, float, bool)):
                                f.attrs[key] = val
                            elif isinstance(val, dict):
                                for k2, v2 in val.items():
                                    if isinstance(v2, (str, int, float, bool)):
                                        f.attrs[f"{key}_{k2}"] = v2

                messagebox.showinfo("Save Complete", f"Results saved to:\n{filepath}")
                save_window.destroy()
            except Exception as e:
                messagebox.showerror("Save Error", str(e))

        tk.Button(save_window, text="Save", command=do_save, bg="#4CAF50", fg="white",
                  font=("Arial", 10, "bold"), width=10).pack(pady=10)
        tk.Button(save_window, text="Cancel", command=save_window.destroy,
                  font=("Arial", 10), width=10).pack(pady=5)

    def on_open(self) -> None:
        self.config.register_module("simulation")
        self._load_measurements()

    def on_close(self) -> None:
        self.cleanup()

# ============================================================================
# 27/32  clotho_gui/module_guis/measurement_manager.py
# ============================================================================

"""
Measurement Manager module - manage ARPES measurement configurations.
"""
import sys
import os

from shared.paths import MEASUREMENTS_FILE_PATH as MEASUREMENTS_FILE

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from clotho_gui.module_guis.base_module import BaseModuleGUI
from shared.events import EventType
from shared.models import Measurement, LightParameters, MappingParameters, ExternalDataParameters
from shared.config import SharedConfig
from utils.mesh_loader import (
    validate_bound_mesh, commit_validation, clear_binding, SUPPORTED_FORMATS,
)


class MeasurementManagerModule(BaseModuleGUI):
    """
    Management module for measurement configurations.
    Handles CRUD operations on measurements stored in JSON.
    """

    MEASUREMENTS_FILE = MEASUREMENTS_FILE  # re-exported for backward compat
    MEASUREMENTS_FILE_PATH = MEASUREMENTS_FILE

    def __init__(self, parent, main_gui):
        super().__init__(parent, main_gui)

        # Measurements storage
        self.measurements = {}  # id -> Measurement
        self.selected_id = None

        # Preview 2D canvas state
        self.preview_mode = 'KxKy'  # 'KxKy' or 'PhiTheta'
        self.current_Kx = None
        self.current_Ky = None
        self.current_Kz = None
        self.current_E = None
        self.current_Phi = None
        self.current_Theta = None
        self.checkpoint_KxKy = []  # For mechanical mode preview

        # Create UI first
        self.create_widgets()

        # Then load existing measurements
        self._load_measurements()

        # Subscribe to events
        self._subscribe_events()

    def create_widgets(self) -> None:
        """Create all module widgets."""
        # Main container - split left/right
        main_container = tk.Frame(self.parent)
        main_container.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Left panel: measurement list
        self._create_list_panel(main_container)

        # Middle panel: measurement details + preview
        self._create_detail_and_preview_panel(main_container)

        # Bottom: action buttons
        self._create_action_buttons()

    def _create_list_panel(self, parent):
        """Create left panel with measurement list."""
        list_frame = tk.LabelFrame(parent, text="Measurements", font=("Arial", 10, "bold"))
        list_frame.pack(side=tk.LEFT, fill=tk.BOTH, padx=(0, 5))

        # Listbox with scrollbar
        list_container = tk.Frame(list_frame)
        list_container.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        scrollbar = tk.Scrollbar(list_container)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.listbox = tk.Listbox(list_container, yscrollcommand=scrollbar.set,
                                  selectmode=tk.EXTENDED, height=20, width=30)
        self.listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.listbox.yview)

        self.listbox.bind('<<ListboxSelect>>', self._on_select)
        self.listbox.bind('<Double-Button-1>', self._on_double_click)

        # Right-click context menu
        self.context_menu = tk.Menu(self.listbox, tearoff=0)
        self.context_menu.add_command(label="Edit", command=self._edit_measurement)
        self.context_menu.add_command(label="Delete", command=self._delete_measurement)
        self.context_menu.add_command(label="Duplicate", command=self._duplicate_measurement)
        self.listbox.bind('<Button-3>', self._on_right_click)

        # Refresh button
        refresh_btn = tk.Button(list_frame, text="Refresh List", command=self._load_measurements)
        refresh_btn.pack(pady=5)

    def _create_detail_and_preview_panel(self, parent):
        """Create middle panel with measurement details and 2D preview."""
        middle_frame = tk.Frame(parent)
        middle_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))

        # Detail section: a LabelFrame (with "Details" title) wraps
        # a permanent header row (verbose toggle) + a content frame
        # (rebuilt on every selection change).  The header sits
        # OUTSIDE the content frame so that destroying the content
        # on selection change does NOT remove the toggle.
        detail_outer = tk.LabelFrame(middle_frame, text="Details", font=("Arial", 10, "bold"))
        detail_outer.pack(fill=tk.BOTH, expand=True)

        # Header: verbose-mode toggle (session-level UI preference,
        # not persisted to JSON).  When checked, _show_measurement_details
        # also renders the verbose-only sections (bound spectral,
        # caches, cached grid, A form, simulation_result, JSON dump).
        # Both the Checkbutton's ``command`` (user click) AND a
        # ``trace_add`` (programmatic ``.set()``) re-render the
        # details panel — the trace is what catches programmatic
        # state changes (e.g. tests, future undo/redo).
        self._details_verbose_var = tk.BooleanVar(value=False)
        self._details_verbose_var.trace_add(
            "write", lambda *args: self._on_details_verbose_toggle(),
        )
        header = tk.Frame(detail_outer)
        header.pack(fill=tk.X, padx=5, pady=(2, 0))
        tk.Checkbutton(
            header, text="Verbose (show all fields)",
            variable=self._details_verbose_var,
            command=self._on_details_verbose_toggle,
            font=("Arial", 9),
        ).pack(side=tk.RIGHT)

        # Content area (rebuilt by _show_measurement_details).  Kept
        # named ``self.detail_frame`` for backward compatibility with
        # the rest of the file (every caller uses it as a container).
        self.detail_frame = tk.Frame(detail_outer)
        self.detail_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Preview section with 2D canvas (now with tabs)
        preview_frame = tk.LabelFrame(middle_frame, text="2D Preview", font=("Arial", 10, "bold"))
        preview_frame.pack(fill=tk.BOTH, expand=True, pady=(5, 0))

        # Tab control for different coordinate views
        self.preview_tabs = ttk.Notebook(preview_frame)
        self.preview_tabs.pack(fill=tk.BOTH, expand=True)

        # Kx-Ky tab
        self.kxky_frame = tk.Frame(self.preview_tabs)
        self.preview_tabs.add(self.kxky_frame, text="Kx-Ky")
        self.kxky_fig = Figure(figsize=(5, 4), dpi=80)
        self.kxky_ax = self.kxky_fig.add_subplot(111)
        self.kxky_canvas = FigureCanvasTkAgg(self.kxky_fig, master=self.kxky_frame)
        self.kxky_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        # Kz-Kx tab
        self.kzkx_frame = tk.Frame(self.preview_tabs)
        self.preview_tabs.add(self.kzkx_frame, text="Kz-Kx")
        self.kzkx_fig = Figure(figsize=(5, 4), dpi=80)
        self.kzkx_ax = self.kzkx_fig.add_subplot(111)
        self.kzkx_canvas = FigureCanvasTkAgg(self.kzkx_fig, master=self.kzkx_frame)
        self.kzkx_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        # Kz-Ky tab
        self.kzky_frame = tk.Frame(self.preview_tabs)
        self.preview_tabs.add(self.kzky_frame, text="Kz-Ky")
        self.kzky_fig = Figure(figsize=(5, 4), dpi=80)
        self.kzky_ax = self.kzky_fig.add_subplot(111)
        self.kzky_canvas = FigureCanvasTkAgg(self.kzky_fig, master=self.kzky_frame)
        self.kzky_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        # Use kxky_ax as the active preview axis (backward compatibility)
        self.preview_fig = self.kxky_fig
        self.preview_ax = self.kxky_ax
        self.preview_canvas = self.kxky_canvas

        # Placeholder for details
        self._show_empty_details()

    def _create_action_buttons(self):
        """Create bottom action buttons."""
        btn_frame = tk.Frame(self.parent)
        btn_frame.pack(fill=tk.X, pady=5)

        tk.Button(btn_frame, text="Add", command=self._add_measurement, bg="#4CAF50", fg="white", width=10).pack(side=tk.LEFT, padx=2)
        tk.Button(btn_frame, text="Edit", command=self._edit_measurement, bg="#2196F3", fg="white", width=10).pack(side=tk.LEFT, padx=2)
        tk.Button(btn_frame, text="Delete", command=self._delete_measurement, bg="#f44336", fg="white", width=10).pack(side=tk.LEFT, padx=2)
        tk.Button(btn_frame, text="Duplicate", command=self._duplicate_measurement, bg="#FF9800", fg="white", width=10).pack(side=tk.LEFT, padx=2)
        tk.Button(btn_frame, text="Preview", command=self._preview_measurement, bg="#9C27B0", fg="white", width=10).pack(side=tk.LEFT, padx=2)
        tk.Button(btn_frame, text="Bind Mesh...", command=self._bind_mesh, bg="#00BCD4", fg="white", width=12).pack(side=tk.LEFT, padx=2)
        tk.Button(btn_frame, text="Unbind", command=self._unbind_mesh, bg="#795548", fg="white", width=10).pack(side=tk.LEFT, padx=2)
        # A(k, Eb) binding (Step 2 forward I = A^2 * |M|^2)
        tk.Button(btn_frame, text="Bind A(k, Eb)...", command=self._bind_spectral, bg="#3F51B5", fg="white", width=14).pack(side=tk.LEFT, padx=2)
        tk.Button(btn_frame, text="Unbind A", command=self._unbind_spectral, bg="#673AB7", fg="white", width=10).pack(side=tk.LEFT, padx=2)

    def _show_empty_details(self):
        """Show placeholder when no measurement selected."""
        for widget in self.detail_frame.winfo_children():
            widget.destroy()
        tk.Label(self.detail_frame, text="Select a measurement to view details",
                 font=("Arial", 12), fg="gray").pack(pady=50)

    def _on_details_verbose_toggle(self):
        """Re-render the details panel when the verbose checkbox is
        toggled.  Only re-renders if a measurement is currently
        selected — otherwise the empty placeholder stays."""
        if self.selected_id is not None and self.selected_id in self.measurements:
            self._show_measurement_details(self.measurements[self.selected_id])

    def _show_measurement_details(self, measurement: Measurement):
        """Show measurement details in the detail panel.

        Layout:
            * **Compact** (default) — basic info, light parameters,
              sample rotation, mapping parameters, external data,
              bound external mesh.  Same as before the verbose
              option was added; no behavioural change for users
              who don't tick the box.
            * **Verbose** (when ``self._details_verbose_var`` is
              set) — adds the following sections in this order:
                1. Bound External Spectral (Step 2 A(k, Eb) binding)
                2. Caches (M / I cache paths, last A form & params)
                3. Cached Authoritative Grid (Step 9 refactor)
                4. Misc (parent_id, simulation_result)
                5. Full JSON dump of ``measurement.to_dict()``
        """
        # Read verbose state.  ``_details_verbose_var`` is created
        # in _create_detail_and_preview_panel and may not exist on
        # very early / very late lifecycle — fall back to False.
        verbose = False
        if hasattr(self, "_details_verbose_var"):
            try:
                verbose = bool(self._details_verbose_var.get())
            except (tk.TclError, ValueError):
                verbose = False

        for widget in self.detail_frame.winfo_children():
            widget.destroy()

        # Basic info
        info_frame = tk.Frame(self.detail_frame)
        info_frame.pack(fill=tk.X, padx=10, pady=10)

        tk.Label(info_frame, text=f"Name: {measurement.name}", font=("Arial", 12, "bold")).pack(anchor=tk.W)
        tk.Label(info_frame, text=f"ID: {measurement.id}").pack(anchor=tk.W)
        tk.Label(info_frame, text=f"Mode: {measurement.mode}").pack(anchor=tk.W)
        tk.Label(info_frame, text=f"Mapping Type: {measurement.mapping_type}").pack(anchor=tk.W)
        tk.Label(info_frame, text=f"Saved: {measurement.is_saved}, Simulated: {measurement.is_simulated}").pack(anchor=tk.W)

        # Light params section (light source parameters only)
        lp = measurement.light_params
        light_frame = tk.LabelFrame(self.detail_frame, text="Light Parameters", font=("Arial", 9, "bold"))
        light_frame.pack(fill=tk.X, padx=10, pady=5)

        light_info = (f"hv={lp.hv} eV, Azimuth={lp.light_azimuth}°, Elevation={lp.light_elevation}°\n"
                      f"Roll={lp.light_roll}°, Pol={lp.light_polType}, Pol_Chi={lp.Pol_Chi}°, Pol_delta={lp.Pol_delta}°\n"
                      f"Slit={lp.slit}")
        tk.Label(light_frame, text=light_info, justify=tk.LEFT).pack(padx=5, pady=5)

        # Sample rotation parameters section
        sample_frame = tk.LabelFrame(self.detail_frame, text="Sample Rotation", font=("Arial", 9, "bold"))
        sample_frame.pack(fill=tk.X, padx=10, pady=5)

        sample_info = f"Omega={lp.omega}°, Theta={lp.theta}°, Phi={lp.phi}°"
        tk.Label(sample_frame, text=sample_info, justify=tk.LEFT).pack(padx=5, pady=5)

        # Mapping params section
        pp = measurement.params
        params_frame = tk.LabelFrame(self.detail_frame, text="Mapping Parameters", font=("Arial", 9, "bold"))
        params_frame.pack(fill=tk.X, padx=10, pady=5)

        if measurement.mode == "simulation_lab":
            params_info = (f"Slit Angle: {pp.slit_angle}deg\n"
                          f"Angle: {pp.angle_start}deg to {pp.angle_end}deg step {pp.angle_step}deg\n"
                          f"MCP Pixels: {measurement.mcp_pixels}\n"
                          f"Eb: {pp.Eb_start} eV to {pp.Eb_end} eV step {pp.Eb_step} eV\n"
                          f"Work Function: {pp.work_func} eV")
        else:  # user_defined_range
            params_info = (f"Kx: {pp.angle_start} to {pp.angle_end} step {pp.angle_step} A^-1\n"
                          f"Ky: {pp.deflect_start} to {pp.deflect_end} step {pp.deflect_step} A^-1\n"
                          f"Eb: {pp.Eb_start} eV to {pp.Eb_end} eV step {pp.Eb_step} eV\n"
                          f"Work Function: {pp.work_func} eV")
        tk.Label(params_frame, text=params_info, justify=tk.LEFT).pack(padx=5, pady=5)

        # External data params section (for user_defined_range with external data)
        if measurement.mode == "user_defined_range":
            ep = measurement.external_params
            if ep.data_mode != "none":
                ext_frame = tk.LabelFrame(self.detail_frame, text="External Data Parameters", font=("Arial", 9, "bold"))
                ext_frame.pack(fill=tk.X, padx=10, pady=5)
                ext_info = f"Data Mode: {ep.data_mode}\n"
                if ep.data_mode == "direct_kxkykzk":
                    ext_info += f"KxKyKz File: {ep.kxkykz_file}\n"
                    ext_info += f"Format: {ep.kxkykz_format}\n"
                    ext_info += f"Orbital Vector File: {ep.orbital_vector_file}\n"
                    ext_info += f"Orbital Basis File: {ep.orbital_basis_file}\n"
                elif ep.data_mode == "kxky_energy":
                    ext_info += f"KxKyEb File: {ep.kxkyeb_file}\n"
                    ext_info += f"Format: {ep.kxkyeb_format}\n"
                    ext_info += f"Has Intensity: {ep.has_intensity}\n"
                    ext_info += f"Orbital Vector File: {ep.kxkyeb_orbital_vector_file}\n"
                    ext_info += f"Orbital Basis File: {ep.kxkyeb_orbital_basis_file}"
                elif ep.data_mode == "vasp_pband":
                    ext_info += f"VASP PBAND File: {ep.vasp_pband_file}\n"
                    ext_info += f"Atom N: {ep.vasp_atom_n}"
                tk.Label(ext_frame, text=ext_info, justify=tk.LEFT).pack(padx=5, pady=5)

        # Bound mesh section (works for any mode, including simulation_lab)
        bm = measurement.bound_mesh
        if bm.is_bound or bm.has_required_files():
            bm_frame = tk.LabelFrame(self.detail_frame, text="Bound External Mesh",
                                     font=("Arial", 9, "bold"))
            bm_frame.pack(fill=tk.X, padx=10, pady=5)
            if bm.is_bound:
                state_color = "#1B5E20"  # dark green
                state_text = (f"Status: BOUND (validated {bm.last_validated_at})\n"
                              f"Grid: Nx={bm.cached_nx}, Ny={bm.cached_ny}, NEb={bm.cached_neb}  "
                              f"({bm.cached_total_points} points)\n"
                              f"Intensity shape: {tuple(bm.cached_intensity_shape)}")
                if bm.cached_n_orbital:
                    state_text += f"\nOrbital-vec shape: {tuple(bm.cached_orbital_vec_shape)} (n_orbital={bm.cached_n_orbital})"
                if bm.cached_basis_labels:
                    state_text += f"\nBasis: {', '.join(bm.cached_basis_labels)}"
                state_text += f"\nKx file: {bm.kx_mesh_file}\nKy file: {bm.ky_mesh_file}\nEb file: {bm.eb_mesh_file}\nIntensity file: {bm.intensity_mesh_file}"
                if bm.orbital_vec_mesh_file:
                    state_text += f"\nOrbital-vec file: {bm.orbital_vec_mesh_file}"
                if bm.orbital_vec_basis_file:
                    state_text += f"\nBasis file: {bm.orbital_vec_basis_file}"
            else:
                state_color = "#B71C1C"  # dark red
                state_text = (f"Status: NOT BOUND (paths set but not yet validated)\n"
                              f"Kx file: {bm.kx_mesh_file or '(none)'}\n"
                              f"Ky file: {bm.ky_mesh_file or '(none)'}\n"
                              f"Eb file: {bm.eb_mesh_file or '(none)'}\n"
                              f"Intensity file: {bm.intensity_mesh_file or '(none)'}")
            tk.Label(bm_frame, text=state_text, justify=tk.LEFT,
                     fg=state_color).pack(padx=5, pady=5, anchor=tk.W)

        # ------------------------------------------------------------------
        # Verbose-only sections (Step 9 + Step 2 caches + A(k, Eb) binding)
        # ------------------------------------------------------------------
        if not verbose:
            return

        # 1) Bound External Spectral (Step 2 A(k, Eb) binding)
        bs = measurement.bound_spectral
        bs_frame = tk.LabelFrame(self.detail_frame, text="Bound External Spectral (A(k, Eb))",
                                 font=("Arial", 9, "bold"))
        bs_frame.pack(fill=tk.X, padx=10, pady=5)
        if bs.is_bound:
            bs_text = (
                f"Status: BOUND (validated {bs.last_validated_at})\n"
                f"A file: {bs.a_mesh_file}\n"
                f"Format: {bs.a_mesh_format}\n"
                f"Interp method: {bs.interp_method}\n"
                f"Shape (Nx, Ny, NEb): ({bs.cached_nx}, {bs.cached_ny}, {bs.cached_neb})  "
                f"total={bs.cached_total_points}\n"
                f"A range: [{bs.cached_a_min:.6g}, {bs.cached_a_max:.6g}]\n"
                f"Σ form: {bs.cached_metadata_form or '(unspecified)'}\n"
                f"Metadata summary: {bs.cached_metadata_summary or '(none)'}\n"
                f"Metadata file: {bs.a_metadata_file or '(none)'}"
            )
            bs_color = "#1B5E20"
        else:
            bs_text = (
                f"Status: NOT BOUND\n"
                f"A file: {bs.a_mesh_file or '(none)'}\n"
                f"Format: {bs.a_mesh_format}\n"
                f"Interp method: {bs.interp_method}"
            )
            bs_color = "#B71C1C"
        tk.Label(bs_frame, text=bs_text, justify=tk.LEFT,
                 fg=bs_color).pack(padx=5, pady=5, anchor=tk.W)

        # 2) Caches (M / I cache paths, last A form & params)
        cache_frame = tk.LabelFrame(self.detail_frame, text="Caches (M / I)",
                                    font=("Arial", 9, "bold"))
        cache_frame.pack(fill=tk.X, padx=10, pady=5)
        m_path = measurement.m_cache_path or "(none — Step 1 not run)"
        i_path = measurement.i_cache_path or "(none — Step 2 not run)"
        a_form = measurement.a_form_name or "(none)"
        a_params = measurement.a_params if measurement.a_params else []
        a_params_str = ", ".join(f"{x:.4g}" for x in a_params) if a_params else "(none)"
        cache_text = (
            f"M cache: {m_path}\n"
            f"I cache: {i_path}\n"
            f"Last A form: {a_form}\n"
            f"Last A params [{len(a_params)}]: {a_params_str}"
        )
        tk.Label(cache_frame, text=cache_text, justify=tk.LEFT).pack(
            padx=5, pady=5, anchor=tk.W)

        # 3) Cached Authoritative Grid (Step 9 refactor)
        grid_frame = tk.LabelFrame(self.detail_frame, text="Cached Authoritative Grid (Step 9)",
                                   font=("Arial", 9, "bold"))
        grid_frame.pack(fill=tk.X, padx=10, pady=5)
        if measurement.cached_kx and measurement.cached_ky and measurement.cached_eb:
            kx_arr = measurement.cached_kx
            ky_arr = measurement.cached_ky
            kz_arr = measurement.cached_kz
            eb_arr = measurement.cached_eb
            kx_step = (kx_arr[1] - kx_arr[0]) if len(kx_arr) > 1 else 0.0
            ky_step = (ky_arr[1] - ky_arr[0]) if len(ky_arr) > 1 else 0.0
            eb_step = (eb_arr[1] - eb_arr[0]) if len(eb_arr) > 1 else 0.0
            grid_text = (
                f"Shape: Nx={len(kx_arr)}, Ny={len(ky_arr)}, NEb={len(eb_arr)}  "
                f"(n_points={measurement.cached_grid_n_points})\n"
                f"Kx range: [{kx_arr[0]:.4g}, {kx_arr[-1]:.4g}]  step={kx_step:.4g}\n"
                f"Ky range: [{ky_arr[0]:.4g}, {ky_arr[-1]:.4g}]  step={ky_step:.4g}\n"
                f"Kz range: [{kz_arr[0]:.4g}, {kz_arr[-1]:.4g}]  ({len(kz_arr)} values)\n"
                f"Eb range: [{eb_arr[0]:.4g}, {eb_arr[-1]:.4g}]  step={eb_step:.4g}\n"
                f"Derived at: {measurement.cached_grid_derived_at or '(unknown)'}"
            )
        else:
            grid_text = "(empty — derive on first use via Simulation Step 1 or 2)"
        tk.Label(grid_frame, text=grid_text, justify=tk.LEFT).pack(
            padx=5, pady=5, anchor=tk.W)

        # 4) Misc (parent_id, simulation_result, mcp_pixels)
        misc_frame = tk.LabelFrame(self.detail_frame, text="Misc",
                                   font=("Arial", 9, "bold"))
        misc_frame.pack(fill=tk.X, padx=10, pady=5)
        misc_text = (
            f"parent_id: {measurement.parent_id if measurement.parent_id is not None else '(none)'}\n"
            f"simulation_result: {measurement.simulation_result or '(none)'}\n"
            f"mcp_pixels: {measurement.mcp_pixels}\n"
            f"external_params.custom_basis_order: "
            f"{measurement.external_params.custom_basis_order or '(default)'}"
        )
        tk.Label(misc_frame, text=misc_text, justify=tk.LEFT).pack(
            padx=5, pady=5, anchor=tk.W)

        # 5) Full JSON dump of measurement.to_dict() — handy for
        #    debugging and verifying JSON round-trip.  Shown last
        #    because it's the longest and the least visually dense.
        import json as _json
        json_frame = tk.LabelFrame(self.detail_frame, text="JSON Dump (to_dict())",
                                   font=("Arial", 9, "bold"))
        json_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        try:
            json_text = _json.dumps(measurement.to_dict(), indent=2, ensure_ascii=False)
        except Exception as e:
            json_text = f"<failed to serialise: {e}>"
        # Use a Text widget with a scrollbar so the user can read
        # long dumps without the panel blowing up vertically.
        json_text_widget = tk.Text(json_frame, height=12, wrap=tk.NONE,
                                    font=("Consolas", 8))
        json_scroll = tk.Scrollbar(json_frame, orient=tk.VERTICAL,
                                   command=json_text_widget.yview)
        json_text_widget.configure(yscrollcommand=json_scroll.set)
        json_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        json_text_widget.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        json_text_widget.insert("1.0", json_text)
        json_text_widget.configure(state="disabled")  # read-only

    def _refresh_list(self):
        """Refresh the measurement listbox."""
        self.listbox.delete(0, tk.END)
        for m in self.measurements.values():
            status = "[S]" if m.is_simulated else "[ ]"
            self.listbox.insert(tk.END, f"{status} {m.name} (ID:{m.id})")

    def _load_measurements(self) -> None:
        """Load measurements from JSON file."""
        import json
        if not os.path.exists(self.MEASUREMENTS_FILE):
            self.measurements = {}
            return

        with open(self.MEASUREMENTS_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)

        self.measurements = {}
        for m_data in data.get('measurements', []):
            m = Measurement.from_dict(m_data)
            self.measurements[m.id] = m

        self._refresh_list()

    def _save_measurements(self) -> None:
        """Save all measurements to JSON file."""
        import json
        data = {
            'next_id': max([m.id for m in self.measurements.values()] + [0]) + 1,
            'measurements': [m.to_dict() for m in self.measurements.values()]
        }
        os.makedirs(os.path.dirname(self.MEASUREMENTS_FILE) or '.', exist_ok=True)
        with open(self.MEASUREMENTS_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    def _on_select(self, event):
        """Handle listbox selection."""
        selection = self.listbox.curselection()
        if not selection:
            return
        name_id = self.listbox.get(selection[0])
        try:
            self.selected_id = int(name_id.split("(ID:")[1].rstrip(")"))
        except:
            return

        if self.selected_id in self.measurements:
            self._show_measurement_details(self.measurements[self.selected_id])
            # Clear previous preview data when selecting
            self.current_Kx = None
            self.current_Ky = None
            self.current_Kz = None
            self.current_E = None
            self.checkpoint_KxKy = []
            # Notify other modules
            self.publish_event(EventType.MEASUREMENT_SELECTED, {'measurement_id': self.selected_id})

    def _on_double_click(self, event):
        """Handle double-click on listbox item to edit."""
        self._edit_measurement()

    def _on_right_click(self, event):
        """Handle right-click on listbox to show context menu."""
        # Select the item under cursor
        selection = self.listbox.nearest(event.y)
        self.listbox.selection_clear(0, tk.END)
        self.listbox.selection_set(selection)
        self.listbox.activate(selection)
        # Update selected_id
        name_id = self.listbox.get(selection)
        try:
            self.selected_id = int(name_id.split("(ID:")[1].rstrip(")"))
        except:
            return
        # Show context menu
        self.context_menu.post(event.x_root, event.y_root)

    def _add_measurement(self) -> None:
        """Open dialog to create new measurement."""
        dialog = MeasurementDialog(self.parent, "Add Measurement")
        if dialog.result:
            m = Measurement(
                id=self._next_id(),
                name=dialog.result['name'],
                mode=dialog.result['mode'],
                mapping_type=dialog.result['mapping_type'],
                params=MappingParameters(**dialog.result['params']),
                light_params=LightParameters(**dialog.result['light_params']),
                external_params=ExternalDataParameters(**dialog.result.get('external_params', {})),
                mcp_pixels=dialog.result.get('mcp_pixels', 100),
            )
            self.measurements[m.id] = m
            self._save_measurements()
            self._refresh_list()
            self._show_measurement_details(m)
            self.publish_event(EventType.MEASUREMENT_CREATED, {'measurement': m.to_dict()})

    def add_measurement_obj(self, m: Measurement) -> None:
        """Add a pre-built Measurement, persist, refresh UI, notify.

        Mirrors the persist+refresh+notify sequence of _add_measurement but
        accepts a fully constructed Measurement (used by programmatic
        callers like the external file generator's "Send to Measurement").
        """
        self.measurements[m.id] = m
        self._save_measurements()
        self._refresh_list()
        self._show_measurement_details(m)
        self.publish_event(EventType.MEASUREMENT_CREATED, {'measurement': m.to_dict()})

    def _edit_measurement(self) -> None:
        """Open dialog to edit selected measurement."""
        if self.selected_id is None or self.selected_id not in self.measurements:
            messagebox.showwarning("No Selection", "Select a measurement to edit")
            return

        m = self.measurements[self.selected_id]
        dialog = MeasurementDialog(self.parent, "Edit Measurement", m)
        if dialog.result:
            m.name = dialog.result['name']
            m.mode = dialog.result['mode']
            m.mapping_type = dialog.result['mapping_type']
            m.params = MappingParameters(**dialog.result['params'])
            m.light_params = LightParameters(**dialog.result['light_params'])
            m.external_params = ExternalDataParameters(**dialog.result.get('external_params', {}))
            m.mcp_pixels = dialog.result.get('mcp_pixels', 100)
            # ``params`` and ``light_params`` were replaced wholesale,
            # so the previously cached (Kx, Ky, Eb) grid no longer
            # matches — invalidate so the next derive is fresh.
            m.invalidate_phase_space_cache()
            self._save_measurements()
            self._refresh_list()
            self._show_measurement_details(m)
            self.publish_event(EventType.MEASUREMENT_UPDATED, {'measurement': m.to_dict()})

    def _delete_measurement(self) -> None:
        """Delete selected measurement(s)."""
        selection = self.listbox.curselection()
        if not selection:
            messagebox.showwarning("No Selection", "Select a measurement to delete")
            return

        # Get all selected IDs
        ids_to_delete = []
        for idx in selection:
            name_id = self.listbox.get(idx)
            try:
                m_id = int(name_id.split("(ID:")[1].rstrip(")"))
                ids_to_delete.append(m_id)
            except:
                continue

        if not ids_to_delete:
            return

        # Confirm delete
        count = len(ids_to_delete)
        if count == 1:
            msg = "Delete this measurement?"
        else:
            msg = f"Delete these {count} measurements?"

        if messagebox.askyesno("Confirm Delete", msg):
            for m_id in ids_to_delete:
                m = self.measurements.pop(m_id, None)
                if m:
                    self.publish_event(EventType.MEASUREMENT_DELETED, {'measurement_id': m.id})
            self.selected_id = None
            self._save_measurements()
            self._refresh_list()
            self._show_empty_details()

    def _duplicate_measurement(self) -> None:
        """Duplicate selected measurement(s)."""
        selection = self.listbox.curselection()
        if not selection:
            messagebox.showwarning("No Selection", "Select a measurement to duplicate")
            return

        # Get all selected IDs
        ids_to_duplicate = []
        for idx in selection:
            name_id = self.listbox.get(idx)
            try:
                m_id = int(name_id.split("(ID:")[1].rstrip(")"))
                ids_to_duplicate.append(m_id)
            except:
                continue

        if not ids_to_duplicate:
            return

        # Duplicate each selected measurement
        new_measurements = []
        for m_id in ids_to_duplicate:
            if m_id not in self.measurements:
                continue
            m = self.measurements[m_id]
            new_m = Measurement(
                id=self._next_id(),
                name=m.name + "_copy",
                mode=m.mode,
                mapping_type=m.mapping_type,
                params=m.params,
                light_params=m.light_params,
                external_params=m.external_params,
                mcp_pixels=m.mcp_pixels,
            )
            self.measurements[new_m.id] = new_m
            new_measurements.append(new_m)

        self._save_measurements()
        self._refresh_list()

        # Show details of last duplicated measurement
        if new_measurements:
            self._show_measurement_details(new_measurements[-1])
            for new_m in new_measurements:
                self.publish_event(EventType.MEASUREMENT_CREATED, {'measurement': new_m.to_dict()})

    def _next_id(self) -> int:
        return max([m.id for m in self.measurements.values()] + [0]) + 1

    def _subscribe_events(self) -> None:
        """Subscribe to events from other modules."""
        self.subscribe_event(EventType.KSPACE_UPDATE, self._on_kspace_update)
        self.subscribe_event(EventType.PLAYGROUND_CONFIG_CHANGED, self._on_playground_config_changed)

    def _on_kspace_update(self, event) -> None:
        """Handle KSPACE_UPDATE event from 3D Playground."""
        Kx = event.data.get('Kx')
        Ky = event.data.get('Ky')
        Kz = event.data.get('Kz')
        E = event.data.get('E')
        if Kx is not None and Ky is not None:
            self.current_Kx = Kx
            self.current_Ky = Ky
            self.current_Kz = Kz
            self.current_E = E
            self._update_preview_2d()

    def _on_playground_config_changed(self, event) -> None:
        """Handle PLAYGROUND_CONFIG_CHANGED event from 3D Playground.

        When user modifies parameters in 3D Playground during preview,
        update the current measurement directly (equiv. to Edit).
        """
        if self.selected_id is None or self.selected_id not in self.measurements:
            return

        m = self.measurements[self.selected_id]

        # Update light_params from event data
        lp = m.light_params
        lp.hv = event.data.get('hv', lp.hv)
        lp.light_azimuth = event.data.get('light_azimuth', lp.light_azimuth)
        lp.light_elevation = event.data.get('light_elevation', lp.light_elevation)
        lp.light_roll = event.data.get('light_roll', lp.light_roll)
        lp.light_polType = event.data.get('light_polType', lp.light_polType)
        lp.Pol_Chi = event.data.get('Pol_Chi', lp.Pol_Chi)
        lp.Pol_delta = event.data.get('Pol_delta', lp.Pol_delta)
        lp.slit = event.data.get('slit', lp.slit)
        lp.omega = event.data.get('omega', lp.omega)
        lp.theta = event.data.get('theta', lp.theta)
        lp.phi = event.data.get('phi', lp.phi)

        # Update params from event data
        if 'work_func' in event.data:
            m.params.work_func = event.data['work_func']
        if 'slit_angle' in event.data:
            m.params.slit_angle = event.data['slit_angle']

        # Several light_params (hv, slit, theta, phi, omega, ...)
        # feed into ``derive_phase_space_grid`` via the
        # ``simulation_lab`` branch (hv → Kz; slit/theta/phi → the
        # ArpesClass T-matrix path). ``work_func`` and ``slit_angle``
        # also feed in. The cached grid would now be stale — clear
        # it so the next derive re-reads the new parameters.
        m.invalidate_phase_space_cache()

        # Refresh the details display to show updated values
        self._show_measurement_details(m)

        # Update Kx/Ky/Kz data for 2D preview
        Kx = event.data.get('Kx')
        Ky = event.data.get('Ky')
        Kz = event.data.get('Kz')
        if Kx is not None and Ky is not None:
            self.current_Kx = Kx
            self.current_Ky = Ky
            self.current_Kz = Kz
            # E data might also be in the event
            if 'E' in event.data:
                self.current_E = event.data['E']
            self._update_preview_2d()

        # Save the updated measurement
        self._save_measurements()

    def _on_coord_toggle(self) -> None:
        """Handle coordinate system toggle - deprecated, now using tabs."""
        pass

    def _update_preview_2d(self) -> None:
        """Update the 2D preview diagram (all three tabs)."""
        # Clear all three tabs
        self.kxky_ax.clear()
        self.kzkx_ax.clear()
        self.kzky_ax.clear()

        m = self.measurements.get(self.selected_id)
        if m is None:
            self.kxky_ax.set_title('Select a measurement and click Preview')
            self.kzkx_ax.set_title('Select a measurement and click Preview')
            self.kzky_ax.set_title('Select a measurement and click Preview')
            self.kxky_canvas.draw()
            self.kzkx_canvas.draw()
            self.kzky_canvas.draw()
            return

        # Check if we have data to display
        has_current_k = self.current_Kx is not None and self.current_Ky is not None
        has_checkpoints = len(self.checkpoint_KxKy) > 0

        # For mechanical mode, we generate data ourselves, so don't require external data
        is_mechanical = (m.mode == 'simulation_lab' and m.mapping_type != 'deflector')

        if not is_mechanical and not has_current_k and not has_checkpoints:
            self.kxky_ax.set_title('No data - click Preview first')
            self.kzkx_ax.set_title('No data - click Preview first')
            self.kzky_ax.set_title('No data - click Preview first')
            self.kxky_canvas.draw()
            self.kzkx_canvas.draw()
            self.kzky_canvas.draw()
            return

        if self.preview_mode == 'KxKy':
            self._draw_kspace_2d()
        else:
            self._draw_anglespace_2d()

        self.kxky_canvas.draw_idle()
        self.kzkx_canvas.draw_idle()
        self.kzky_canvas.draw_idle()

    def _draw_kspace_2d(self) -> None:
        """Draw Kx-Ky 2D preview at Eb=0 (Fermi Surface).

        Three modes:
        - Mechanical: black dots from checkpoints, blue lines connect centroids
        - Deflector: black points from 3D PG + green 5% opacity points (slit xy)
        - User-Defined: red scatter from current_Kx/Ky or from params
        """
        m = self.measurements.get(self.selected_id)
        if m is None:
            self.kxky_ax.set_title('No measurement selected')
            return

        # Check if we have data to display
        has_current_k = self.current_Kx is not None and self.current_Ky is not None
        has_checkpoints = len(self.checkpoint_KxKy) > 0

        # For mechanical mode, we generate data ourselves, so don't require external data
        is_mechanical = (m.mode == 'simulation_lab' and m.mapping_type != 'deflector')

        if not is_mechanical and not has_current_k and not has_checkpoints:
            self.kxky_ax.set_title('No data - click Preview first')
            return

        try:
            hv = m.light_params.hv
            work_func = m.params.work_func
            E_fermi = hv - work_func  # Kinetic energy at Fermi level (Eb=0)

            # Calculate theoretical K magnitude at Eb=0
            angleMomentumFactor = 0.5123167183023806  # A^-1 / sqrt(eV)
            Kmax_theoretical = angleMomentumFactor * np.sqrt(E_fermi)

            if m.mode == 'simulation_lab':
                if m.mapping_type == 'deflector':
                    self._draw_deflector_kspace(m, E_fermi, Kmax_theoretical)
                else:
                    self._draw_mechanical_kspace(m, E_fermi, Kmax_theoretical)
            else:  # user_defined_range
                self._draw_userdefined_kspace(m, E_fermi, Kmax_theoretical)

        except Exception as e:
            self.kxky_ax.set_title(f'Error: {e}')
            self.kzkx_ax.set_title(f'Error: {e}')
            self.kzky_ax.set_title(f'Error: {e}')

    def _draw_mechanical_kspace(self, m, E_fermi, Kmax_theoretical) -> None:
        """Draw Kx-Ky for Mechanical mode:
        - Black dots: K vectors at Eb=0, transformed from LAB frame to SAMPLE frame via T matrix
        - Red dot: K vector for base sample rotation at Eb=0

        For slit x: theta varies (perp_angle), phi fixed at base_phi, emission angle AA=90°
        For slit y: phi varies (perp_angle), theta fixed at base_theta, emission angle AA=90°

        KKx, KKy, KKz are LAB frame emission K vectors (fixed at AA=90°),
        then transformed via T matrix to SAMPLE frame K vectors.
        """
        from module_guis.arpes import arpes as ArpesClass

        lp = m.light_params
        pp = m.params
        angleMomentumFactor = 0.5123167183023806  # Å^-1 / sqrt(eV)

        # Perpendicular angle sequence (from mapping parameters)
        angle_start = pp.angle_start
        angle_end = pp.angle_end
        angle_step = pp.angle_step
        perp_angles = np.arange(angle_start, angle_end + angle_step/2, angle_step)

        # Base sample rotation
        base_theta = lp.theta
        base_phi = lp.phi
        base_omega = lp.omega

        slit = lp.slit if lp.slit in ('x', 'y') else 'x'

        # Create arpes instance with base parameters
        arpes_inst = ArpesClass(
            hv=lp.hv,
            work_func=pp.work_func,
            light_azimuth=lp.light_azimuth,
            light_elevation=lp.light_elevation,
            light_roll=lp.light_roll,
            slit=slit,
            omega=base_omega,
            theta=base_theta,
            phi=base_phi,
            light_polType=lp.light_polType,
            Pol_Chi=lp.Pol_Chi,
            Pol_delta=lp.Pol_delta,
            slitAcceptedAngle=pp.slit_angle,
            mcpPixels={'angle': m.mcp_pixels, 'Ek': m.mcp_pixels}
        )

        kmag = angleMomentumFactor * np.sqrt(E_fermi)  # K magnitude at Eb=0

        # MCP pixel-based emission angle array AA (in degrees, then converted to radians)
        # Same as arpes.py: np.linspace(-self.slitAcceptedAngle+90, self.slitAcceptedAngle+90, self.mcpPixels)
        AA_deg = np.linspace(-pp.slit_angle / 2 + 90, pp.slit_angle / 2 + 90, m.mcp_pixels)
        AA = np.radians(AA_deg)
        KK = kmag

        # Compute LAB frame K vector components (same for all perp_angles, fixed emission)
        if slit == 'x':
            # Emission in y-z plane of sample frame: KKx=0, KKy=KK*sin(AA), KKz=KK*cos(AA)
            KKx_lab = KK * np.cos(AA)
            KKy_lab = KK * np.sin(AA)
            KKz_lab = np.zeros_like(AA)
        else:
            # Emission in x-z plane of sample frame: KKx=KK*sin(AA), KKy=0, KKz=KK*cos(AA)
            KKx_lab = np.zeros_like(AA)
            KKy_lab = KK * np.sin(AA)
            KKz_lab = KK * np.cos(AA)

        # Calculate K vectors in SAMPLE frame by transforming LAB frame K via T matrix
        # For each perp_angle, generate len(AA) K vectors (one per MCP pixel emission angle)
        black_Kx, black_Ky, black_Kz = [], [], []
        for perp_angle in perp_angles:
            # Set sample rotation for this perpendicular angle
            if slit == 'x':
                # For slit x: theta varies with perp_angle, phi fixed
                arpes_inst.theta = base_theta + perp_angle
                arpes_inst.phi = base_phi
            else:
                # For slit y: phi varies with perp_angle, theta fixed
                arpes_inst.theta = base_theta
                arpes_inst.phi = base_phi + perp_angle
            arpes_inst.omega = base_omega
            arpes_inst.gen_Rmatrix()
            arpes_inst.gen_Tmatrix()

            # Transform from LAB frame to SAMPLE frame using T matrix
            # K_sample = T @ K_lab (T maps lab→sample)
            K_sample = arpes_inst.T @ np.array([KKx_lab, KKy_lab, KKz_lab])
            black_Kx.append(K_sample[0])
            black_Ky.append(K_sample[1])
            black_Kz.append(K_sample[2])

        # Draw on Kx-Ky tab
        self.kxky_ax.scatter(black_Kx, black_Ky, s=10, c='black', alpha=1, label='Angle grid')

        # Draw on Kx-Kz tab (Kx on x-axis, Kz on y-axis)
        self.kzkx_ax.scatter(black_Kx, black_Kz, s=10, c='black', alpha=1, label='Angle grid')

        # Draw on Ky-Kz tab (Ky on x-axis, Kz on y-axis)
        self.kzky_ax.scatter(black_Ky, black_Kz, s=10, c='black', alpha=1, label='Angle grid')

        # Calculate and draw red dot for base sample rotation at Eb=0
        # Use central AA emission angle (perpendicular to sample surface)
        arpes_inst.theta = base_theta
        arpes_inst.phi = base_phi
        arpes_inst.omega = base_omega
        arpes_inst.gen_Rmatrix()
        arpes_inst.gen_Tmatrix()
        K_Sample_base = arpes_inst.T @ np.array([KKx_lab, KKy_lab, KKz_lab])

        # Red dot on Kx-Ky
        self.kxky_ax.scatter([K_Sample_base[0]], [K_Sample_base[1]], s=10, c='red', alpha=1.0, label='Base (θ,φ)')
        # Red dot on Kx-Kz
        self.kzkx_ax.scatter([K_Sample_base[0]], [K_Sample_base[2]], s=10, c='red', alpha=1.0, label='Base (θ,φ)')
        # Red dot on Ky-Kz
        self.kzky_ax.scatter([K_Sample_base[1]], [K_Sample_base[2]], s=10, c='red', alpha=1.0, label='Base (θ,φ)')

        self._finalize_all_tabs(E_fermi, Kmax_theoretical)

    def _draw_deflector_kspace(self, m, E_fermi, Kmax_theoretical) -> None:
        """Draw Kx-Ky for Deflector mode:
        - Black dots: K vectors at Eb=0, transformed from LAB frame to SAMPLE frame via T matrix
        - Red dot: K vector for base sample rotation at Eb=0

        For slit x/y: deflector scans perpendicular angle (perp_angle) with fixed emission (AA=90°)
        For slit xy: deflector scans polar angle (AA) and full azimuth (BB), T matrix fixed at base sample rotation
        """
        from module_guis.arpes import arpes as ArpesClass

        lp = m.light_params
        pp = m.params
        angleMomentumFactor = 0.5123167183023806  # Å^-1 / sqrt(eV)

        # Base sample rotation
        base_theta = lp.theta
        base_phi = lp.phi
        base_omega = lp.omega

        slit = lp.slit if lp.slit in ('x', 'y', 'xy') else 'xy'

        # Create arpes instance with base parameters
        arpes_inst = ArpesClass(
            hv=lp.hv,
            work_func=pp.work_func,
            light_azimuth=lp.light_azimuth,
            light_elevation=lp.light_elevation,
            light_roll=lp.light_roll,
            slit=slit,
            omega=base_omega,
            theta=base_theta,
            phi=base_phi,
            light_polType=lp.light_polType,
            Pol_Chi=lp.Pol_Chi,
            Pol_delta=lp.Pol_delta,
            slitAcceptedAngle=pp.slit_angle,
            mcpPixels={'angle': m.mcp_pixels, 'Ek': m.mcp_pixels}
        )

        kmag = angleMomentumFactor * np.sqrt(E_fermi)  # K magnitude at Eb=0

        if slit == 'x':
            # slit x: AA varies with mcp_pixels, phi fixed at base_phi
            AA_deg = np.linspace(-pp.slit_angle / 2 + 90, pp.slit_angle / 2 + 90, m.mcp_pixels)
            AA = np.radians(AA_deg)
            KK = kmag
            # LAB frame K vectors: KKx=KK*cos(AA), KKy=KK*sin(AA), KKz=0
            KKx_lab = KK * np.cos(AA)
            KKy_lab = KK * np.sin(AA)
            KKz_lab = np.zeros_like(AA)

            # T matrix varies with sample rotation (perp_angle via base_theta)
            angle_start = pp.angle_start
            angle_end = pp.angle_end
            angle_step = pp.angle_step
            perp_angles = np.arange(angle_start, angle_end + angle_step/2, angle_step)

            black_Kx, black_Ky, black_Kz = [], [], []
            for perp_angle in perp_angles:
                arpes_inst.theta = base_theta + perp_angle
                arpes_inst.phi = base_phi
                arpes_inst.omega = base_omega
                arpes_inst.gen_Rmatrix()
                arpes_inst.gen_Tmatrix()

                K_sample = arpes_inst.T @ np.array([KKx_lab, KKy_lab, KKz_lab])
                black_Kx.append(K_sample[0])
                black_Ky.append(K_sample[1])
                black_Kz.append(K_sample[2])

            # Red dot: base sample rotation, use central AA
            arpes_inst.theta = base_theta
            arpes_inst.phi = base_phi
            arpes_inst.omega = base_omega
            arpes_inst.gen_Rmatrix()
            arpes_inst.gen_Tmatrix()
            
            K_Sample_base = arpes_inst.T @ np.array([KKx_lab, KKy_lab, KKz_lab])

        elif slit == 'y':
            # slit y: AA varies with mcp_pixels, theta fixed at base_theta
            AA_deg = np.linspace(-pp.slit_angle / 2 + 90, pp.slit_angle / 2 + 90, m.mcp_pixels)
            AA = np.radians(AA_deg)
            KK = kmag
            # LAB frame K vectors: KKx=0, KKy=KK*sin(AA), KKz=KK*cos(AA)
            KKx_lab = np.zeros_like(AA)
            KKy_lab = KK * np.sin(AA)
            KKz_lab = KK * np.cos(AA)

            # T matrix varies with sample rotation (perp_angle via base_phi)
            angle_start = pp.angle_start
            angle_end = pp.angle_end
            angle_step = pp.angle_step
            perp_angles = np.arange(angle_start, angle_end + angle_step/2, angle_step)

            black_Kx, black_Ky, black_Kz = [], [], []
            for perp_angle in perp_angles:
                arpes_inst.theta = base_theta
                arpes_inst.phi = base_phi + perp_angle
                arpes_inst.omega = base_omega
                arpes_inst.gen_Rmatrix()
                arpes_inst.gen_Tmatrix()

                K_sample = arpes_inst.T @ np.array([KKx_lab, KKy_lab, KKz_lab])
                black_Kx.append(K_sample[0])
                black_Ky.append(K_sample[1])
                black_Kz.append(K_sample[2])

            # Red dot: base sample rotation, use central AA
            arpes_inst.theta = base_theta
            arpes_inst.phi = base_phi
            arpes_inst.omega = base_omega
            arpes_inst.gen_Rmatrix()
            arpes_inst.gen_Tmatrix()
            
            K_Sample_base = arpes_inst.T @ np.array([KKx_lab, KKy_lab, KKz_lab])

        else:  # slit == 'xy'
            # slit xy: deflector scans polar angle (AA) and full azimuth (BB), T matrix fixed at base sample rotation
            # AA: polar angle from mcp_pixels, BB: azimuth from mcp_pixels
            AA_deg = np.linspace(-pp.slit_angle / 2 + 90, pp.slit_angle / 2 + 90, m.mcp_pixels)
            BB_deg = np.linspace(0, 360, m.mcp_pixels)
            AA = np.radians(AA_deg)
            BB = np.radians(BB_deg)

            # Fixed T matrix at base sample rotation
            arpes_inst.gen_Rmatrix()
            arpes_inst.gen_Tmatrix()

            # Generate meshgrid for AA and BB
            AA_grid, BB_grid = np.meshgrid(AA, BB, indexing='ij')
            AA_flat = AA_grid.flatten()
            BB_flat = BB_grid.flatten()

            KK = kmag
            k_para = KK * np.cos(AA_flat)
            k_perp = KK * np.sin(AA_flat)

            # LAB frame K vectors: spherical coordinates -> Cartesian
            KKx_lab = k_para * np.cos(BB_flat)
            KKy_lab = k_perp
            KKz_lab = k_para * np.sin(BB_flat)

            # Transform from LAB frame to SAMPLE frame using T matrix
            K_lab = np.array([KKx_lab, KKy_lab, KKz_lab])
            K_sample = arpes_inst.T @ K_lab

            black_Kx = K_sample[0].tolist()
            black_Ky = K_sample[1].tolist()
            black_Kz = K_sample[2].tolist()

            # Red dot: base sample rotation, use central AA and BB=0
            aa_base = AA[len(AA) // 2]
            bb_base = 0.0
            k_para_base = KK * np.cos(aa_base)
            k_perp_base = KK * np.sin(aa_base)
            KKx_lab_base = k_para_base * np.cos(bb_base)
            KKy_lab_base = k_perp_base
            KKz_lab_base = k_para_base * np.sin(bb_base)
            K_Sample_base = arpes_inst.T @ np.array([KKx_lab_base, KKy_lab_base, KKz_lab_base])

        # Draw on Kx-Ky tab
        self.kxky_ax.scatter(black_Kx, black_Ky, s=10, c='black', alpha=1, label='Angle grid')

        # Draw on Kx-Kz tab (Kx on x-axis, Kz on y-axis)
        self.kzkx_ax.scatter(black_Kx, black_Kz, s=10, c='black', alpha=1, label='Angle grid')

        # Draw on Ky-Kz tab (Ky on x-axis, Kz on y-axis)
        self.kzky_ax.scatter(black_Ky, black_Kz, s=10, c='black', alpha=1, label='Angle grid')

        # Red dot on Kx-Ky
        self.kxky_ax.scatter([K_Sample_base[0]], [K_Sample_base[1]], s=10, c='red', alpha=1.0, label='Base (θ,φ)')
        # Red dot on Kx-Kz
        self.kzkx_ax.scatter([K_Sample_base[0]], [K_Sample_base[2]], s=10, c='red', alpha=1.0, label='Base (θ,φ)')
        # Red dot on Ky-Kz
        self.kzky_ax.scatter([K_Sample_base[1]], [K_Sample_base[2]], s=10, c='red', alpha=1.0, label='Base (θ,φ)')

        self._finalize_all_tabs(E_fermi, Kmax_theoretical)

    def _draw_userdefined_kspace(self, m, E_fermi, Kmax_theoretical) -> None:
        """Draw Kx-Ky for User-Defined mode: red rectangular grid.

        User-Defined mode uses external data if loaded, otherwise uses params to generate Kx/Ky grid.
        """
        # Check if external data has been loaded via Preview
        if self.current_Kx is not None and self.current_Ky is not None:
            # Use external data
            Kx_flat = self.current_Kx.flatten() if self.current_Kx.ndim > 1 else self.current_Kx
            Ky_flat = self.current_Ky.flatten() if self.current_Ky.ndim > 1 else self.current_Ky

            self.kxky_ax.scatter(Kx_flat, Ky_flat, s=3, c='red', alpha=0.6, label='External KxKy')

            if self.current_Kz is not None:
                Kz_flat = self.current_Kz.flatten() if self.current_Kz.ndim > 1 else self.current_Kz
                self.kzkx_ax.scatter(Kx_flat, Kz_flat, s=3, c='red', alpha=0.6, label='External Kz-Kx')
                self.kzky_ax.scatter(Ky_flat, Kz_flat, s=3, c='red', alpha=0.6, label='External Kz-Ky')
            else:
                self.kzkx_ax.set_title('Kz not available')
                self.kzky_ax.set_title('Kz not available')

            self._finalize_all_tabs(E_fermi, Kmax_theoretical)
            return

        # Fall back to manual params
        pp = m.params
        kx_min, kx_max = pp.angle_start, pp.angle_end
        ky_min, ky_max = pp.deflect_start, pp.deflect_end

        kx_step = (kx_max - kx_min) / max(1, int((kx_max - kx_min) / pp.angle_step)) if pp.angle_step > 0 else 0.05
        ky_step = (ky_max - ky_min) / max(1, int((ky_max - ky_min) / pp.deflect_step)) if pp.deflect_step > 0 else 0.05

        kx_range = np.arange(kx_min, kx_max + kx_step, kx_step)
        ky_range = np.arange(ky_min, ky_max + ky_step, ky_step)
        Kx_grid, Ky_grid = np.meshgrid(kx_range, ky_range)

        # scatter requires 1D arrays, so flatten the meshgrid
        self.kxky_ax.scatter(Kx_grid.flatten(), Ky_grid.flatten(), s=3, c='red', alpha=0.6, label='User-defined K range')
        self.kzkx_ax.set_title('Kz not available')
        self.kzky_ax.set_title('Kz not available')

        self._finalize_all_tabs(E_fermi, Kmax_theoretical)

    def _finalize_kspace_plot(self, E_fermi, Kmax_theoretical) -> None:
        """Finalize the Kx-Ky plot with common settings (legacy, for single canvas)."""
        self.preview_ax.set_xlabel('Kx (A^-1)')
        self.preview_ax.set_ylabel('Ky (A^-1)')
        self.preview_ax.set_title(f'Eb=0 (Ekin={E_fermi:.3f} eV)')
        self.preview_ax.set_aspect('equal', adjustable='box')
        self.preview_ax.grid(True, alpha=0.3)

        # Draw Fermi surface boundary circle
        theta = np.linspace(0, 2*np.pi, 100)
        circle_x = Kmax_theoretical * np.cos(theta)
        circle_y = Kmax_theoretical * np.sin(theta)
        self.preview_ax.plot(circle_x, circle_y, 'b--', alpha=0.7, linewidth=2,
                             label=f'Fs boundary (Kmax={Kmax_theoretical:.4f} A^-1)')

        # Annotation
        self.preview_ax.annotate(f'Max K = {Kmax_theoretical:.4f} A^-1',
                                 xy=(Kmax_theoretical * 0.7, Kmax_theoretical * 0.7),
                                 fontsize=8, color='blue',
                                 bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))

        self.preview_ax.legend(loc='upper right', fontsize=8)
        self.preview_ax.set_xlim([-Kmax_theoretical * 1.2, Kmax_theoretical * 1.2])
        self.preview_ax.set_ylim([-Kmax_theoretical * 1.2, Kmax_theoretical * 1.2])

    def _finalize_all_tabs(self, E_fermi, Kmax_theoretical) -> None:
        """Finalize all three K-space tabs with common settings."""
        for ax, xlabel, ylabel, title in [
            (self.kxky_ax, 'Kx (A^-1)', 'Ky (A^-1)', f'Kx-Ky Eb=0 (Ekin={E_fermi:.3f} eV)'),
            (self.kzkx_ax, 'Kx (A^-1)', 'Kz (A^-1)', f'Kx-Kz Eb=0 (Ekin={E_fermi:.3f} eV)'),
            (self.kzky_ax, 'Ky (A^-1)', 'Kz (A^-1)', f'Ky-Kz Eb=0 (Ekin={E_fermi:.3f} eV)')
        ]:
            ax.set_xlabel(xlabel)
            ax.set_ylabel(ylabel)
            ax.set_title(title)
            ax.set_aspect('equal', adjustable='box')
            ax.grid(True, alpha=0.3)
            if ax.get_legend() is not None:
                ax.legend(loc='upper right', fontsize=8)
            ax.set_xlim([-Kmax_theoretical * 1.2, Kmax_theoretical * 1.2])
            ax.set_ylim([-Kmax_theoretical * 1.2, Kmax_theoretical * 1.2])

        # Draw Fermi surface boundary circle on Kx-Ky
        theta = np.linspace(0, 2*np.pi, 100)
        circle_x = Kmax_theoretical * np.cos(theta)
        circle_y = Kmax_theoretical * np.sin(theta)
        self.kxky_ax.plot(circle_x, circle_y, 'b--', alpha=0.7, linewidth=2,
                          label=f'Fs boundary (Kmax={Kmax_theoretical:.4f} A^-1)')
        self.kxky_ax.annotate(f'Max K = {Kmax_theoretical:.4f} A^-1',
                              xy=(Kmax_theoretical * 0.7, Kmax_theoretical * 0.7),
                              fontsize=8, color='blue',
                              bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))

        # Refresh canvases
        self.kxky_canvas.draw_idle()
        self.kzkx_canvas.draw_idle()
        self.kzky_canvas.draw_idle()

    def _draw_anglespace_2d(self) -> None:
        """Draw Phi-Theta 2D preview."""
        # For angle space, we can convert from Kx/Ky or show the mapping range
        pp = self.measurements[self.selected_id].params if self.selected_id else None
        lp = self.measurements[self.selected_id].light_params if self.selected_id else None

        if pp and lp:
            # Draw angle mapping range
            angles = np.linspace(pp.angle_start, pp.angle_end, 50)
            thetas = np.linspace(pp.angle_start, pp.angle_end, 50)
            Theta, Phi = np.meshgrid(thetas, angles)
            self.preview_ax.contourf(Phi, Theta, np.ones_like(Phi), levels=1, alpha=0.3, colors=['lightblue'])
            self.preview_ax.set_xlabel('Phi (deg)')
            self.preview_ax.set_ylabel('Theta (deg)')
            self.preview_ax.set_title('Phi-Theta Mapping Range')
            self.preview_ax.grid(True, alpha=0.3)
        else:
            self.preview_ax.set_title('No data')

    def _preview_measurement(self) -> None:
        """Trigger preview in 3D Playground for selected measurement."""
        if self.selected_id is None or self.selected_id not in self.measurements:
            messagebox.showwarning("No Selection", "Select a measurement to preview")
            return

        m = self.measurements[self.selected_id]

        # Clear previous checkpoint data
        self.checkpoint_KxKy = []

        # Handle user_defined_range with external data
        if m.mode == "user_defined_range" and m.external_params.data_mode != "none":
            # First publish PREVIEW_REQUESTED to set has_external_data_mode flag in playground
            self.publish_event(EventType.PREVIEW_REQUESTED, {
                'measurement': m.to_dict(),
                'measurement_id': self.selected_id,
            })
            # Then load external data and publish KSPACE_UPDATE
            self._load_external_data_for_preview(m)
            # Update 2D preview display
            self._update_preview_2d()
        else:
            # Publish PREVIEW_REQUESTED event for normal cases
            self.publish_event(EventType.PREVIEW_REQUESTED, {
                'measurement': m.to_dict(),
                'measurement_id': self.selected_id,
            })

    def _load_external_data_for_preview(self, m) -> None:
        """Load Kx, Ky, Kz from external data files for preview."""
        ext = m.external_params
        data_type = ext.data_mode

        try:
            if data_type == "direct_kxkykzk":
                # Load Kx, Ky, Kz directly from file
                Kx, Ky, Kz = self._load_kxkykz_preview(ext.kxkykz_file, ext.kxkykz_format)
                self.current_Kx = Kx
                self.current_Ky = Ky
                self.current_Kz = Kz
                self.current_E = None

            elif data_type == "kxky_energy":
                # Load Kx, Ky, Eb from file and calculate Kz via energy conservation
                result = self._load_kxkyeb_preview(ext.kxkyeb_file, ext.kxkyeb_format, ext.has_intensity)
                Kx, Ky, Eb_data = result[:3]
                hv = m.light_params.hv
                work_func = m.params.work_func
                Kz = self._calc_kz_from_energy_preview(Kx, Ky, Eb_data, hv, work_func)
                self.current_Kx = Kx
                self.current_Ky = Ky
                self.current_Kz = Kz
                self.current_E = Eb_data

            elif data_type == "vasp_pband":
                # Load from VASP PBAND file
                Kx, Ky, Kz, E = self._load_vasp_preview(ext.vasp_pband_file, ext.vasp_atom_n)
                self.current_Kx = Kx
                self.current_Ky = Ky
                self.current_Kz = Kz
                self.current_E = E

            # Publish KSPACE_UPDATE event for 3D Playground
            self.publish_event(EventType.KSPACE_UPDATE, {
                'Kx': self.current_Kx,
                'Ky': self.current_Ky,
                'Kz': self.current_Kz,
                'E': self.current_E,
            })

        except Exception as e:
            messagebox.showerror("Error", f"Failed to load external data: {e}")

    def _load_kxkykz_preview(self, filepath: str, fmt: str) -> tuple:
        """Load Kx, Ky, Kz from file for preview."""
        if fmt == "npy":
            data = np.load(filepath)
        elif fmt == "csv":
            data = np.loadtxt(filepath, delimiter=',')
        else:
            data = np.loadtxt(filepath)
        return data[:, 0], data[:, 1], data[:, 2]

    def _load_kxkyeb_preview(self, filepath: str, fmt: str, has_intensity: bool) -> tuple:
        """Load Kx, Ky, Eb from file for preview."""
        if fmt == "npy":
            data = np.load(filepath)
        elif fmt == "csv":
            data = np.loadtxt(filepath, delimiter=',')
        else:
            data = np.loadtxt(filepath)
        if has_intensity:
            return data[:, 0], data[:, 1], data[:, 2], data[:, 3]
        else:
            return data[:, 0], data[:, 1], data[:, 2]

    def _load_vasp_preview(self, filepath: str, atom_n: int) -> tuple:
        """Load Kx, Ky, Kz, E from VASP PBAND file for preview."""
        from clotho import Clotho
        clo = Clotho(hv=6.994)
        clo.Read_VASP_PBAND(filepath, atom_n)
        return clo.Kx, clo.Ky, clo.Kz, clo.energy

    def _calc_kz_from_energy_preview(self, Kx, Ky, Eb_data, hv, work_func) -> np.ndarray:
        """Calculate Kz from energy conservation for preview."""
        # Handle possible 2D Eb_data (from intensity data)
        Eb_flat = Eb_data.flatten() if Eb_data.ndim > 1 else Eb_data

        # Ensure Kx, Ky are 1D
        Kx_flat = Kx.flatten() if Kx.ndim > 1 else Kx
        Ky_flat = Ky.flatten() if Ky.ndim > 1 else Ky

        # Pad or truncate Eb_flat to match Kx size
        n_pts = len(Kx_flat)
        if len(Eb_flat) < n_pts:
            Eb_flat = np.pad(Eb_flat, (0, n_pts - len(Eb_flat)), mode='edge')
        elif len(Eb_flat) > n_pts:
            Eb_flat = Eb_flat[:n_pts]

        # Ekin = hv - work_func - Eb
        Ekin = hv - work_func - np.abs(Eb_flat)  # Eb is negative, use abs for calculation
        Ekin = np.clip(Ekin, 0, None)

        # K^2 = (0.5123)^2 * Ekin
        angleMomentumFactor = 0.5123167183023806
        Ksq = (angleMomentumFactor ** 2) * Ekin
        Kmag = np.sqrt(Ksq)

        # Kz = sqrt(K^2 - Kx^2 - Ky^2)
        Kx_sq = Kx_flat ** 2
        Ky_sq = Ky_flat ** 2
        Kz_sq = Kmag ** 2 - Kx_sq - Ky_sq
        Kz_sq = np.clip(Kz_sq, 0, None)
        return np.sqrt(Kz_sq)

    def on_open(self) -> None:
        self.config.register_module("measurement_manager")
        self._load_measurements()

    def on_close(self) -> None:
        self.cleanup()

    # ------------------------------------------------------------------
    # Bound external mesh (Kx, Ky, Eb, Intensity, optional Orbital_vec)
    # ------------------------------------------------------------------
    def _bind_mesh(self) -> None:
        """Open dialog to bind external mesh files to selected measurement."""
        if self.selected_id is None or self.selected_id not in self.measurements:
            messagebox.showwarning("No Selection",
                                   "Select a measurement first to bind a mesh to it.")
            return
        m = self.measurements[self.selected_id]
        dlg = BindMeshDialog(self.parent, "Bind External Mesh", m.bound_mesh)
        if dlg.result is not None:
            m.bound_mesh = dlg.result
            self._save_measurements()
            self._show_measurement_details(m)
            self.publish_event(EventType.MEASUREMENT_UPDATED,
                               {'measurement': m.to_dict()})

    def _unbind_mesh(self) -> None:
        """Clear the bound mesh on the selected measurement (keeps file paths, drops binding state)."""
        if self.selected_id is None or self.selected_id not in self.measurements:
            messagebox.showwarning("No Selection",
                                   "Select a measurement first to unbind its mesh.")
            return
        m = self.measurements[self.selected_id]
        if not m.bound_mesh.has_required_files() and not m.bound_mesh.is_bound:
            messagebox.showinfo("Nothing to unbind",
                                "Selected measurement has no bound mesh.")
            return
        if not messagebox.askyesno("Unbind mesh",
                                    "Clear the mesh binding on this measurement?\n"
                                    "(File paths will be removed.)"):
            return
        # Replace with a fresh empty BoundExternalMesh
        from shared.models import BoundExternalMesh
        m.bound_mesh = BoundExternalMesh()
        self._save_measurements()
        self._show_measurement_details(m)
        self.publish_event(EventType.MEASUREMENT_UPDATED,
                           {'measurement': m.to_dict()})

    # ------------------------------------------------------------------
    # Bound external A(k, Eb) spectral function
    # (Step 2 forward I = A^2 * |M|^2 input — typically from the TB
    # pipeline, but any .npz with a 3-D A array is accepted.)
    # ------------------------------------------------------------------
    def _bind_spectral(self) -> None:
        """Open dialog to bind an external A(k, Eb) file to the selected measurement.

        Defensive flow (2026-06-13 hardening): every step writes a
        trace to ``clotho_gui/data/bind_a_debug.log`` so that a
        user-reported "still NOT BOUND after OK" can be diagnosed
        from the log file alone, without instrumenting their session.
        """
        def _log(**kwargs) -> None:
            try:
                from shared.paths import DATA_DIR
                os.makedirs(DATA_DIR, exist_ok=True)
                log_path = os.path.join(DATA_DIR, "bind_a_debug.log")
                with open(log_path, "a", encoding="utf-8") as f:
                    f.write(f"mm_bind: {kwargs!r}\n")
            except Exception:
                pass

        _log(event="enter", selected_id=self.selected_id,
             measurement_ids=list(self.measurements.keys()))

        if self.selected_id is None or self.selected_id not in self.measurements:
            _log(event="no_selection")
            messagebox.showwarning(
                "No Selection",
                "Select a measurement first to bind an A(k, Eb) to it.",
            )
            return
        m = self.measurements[self.selected_id]
        _log(event="dialog_open", mid=m.id,
             bound_is_bound=m.bound_spectral.is_bound,
             bound_a_file=m.bound_spectral.a_mesh_file)

        dlg = BindSpectralDialog(self.parent, "Bind External A(k, Eb)", m.bound_spectral)
        # NB: BindSpectralDialog calls ``self.wait_window()`` at the
        # end of __init__, so by the time we get here the dialog has
        # been destroyed (either by OK, Cancel, or the WM close button)
        # and ``dlg.result`` reflects whatever the user did.
        _log(event="dialog_closed", result_is_none=dlg.result is None,
             result_is_bound=getattr(dlg.result, "is_bound", None) if dlg.result else None,
             result_a_file=getattr(dlg.result, "a_mesh_file", None) if dlg.result else None)

        if dlg.result is None:
            # User cancelled, or validation never succeeded and the
            # dialog was somehow closed without a result.  Nothing
            # to do — the previous binding is preserved as-is.
            _log(event="no_result_keep_old")
            return

        # CRITICAL: assign BEFORE the save so the in-memory state and
        # the JSON file both reflect the new binding.  Capture a
        # back-reference first so we can verify the assignment took.
        old_binding_id = id(m.bound_spectral)
        m.bound_spectral = dlg.result
        new_binding_id = id(m.bound_spectral)
        _log(event="assigned", old_id=old_binding_id, new_id=new_binding_id,
             is_bound=m.bound_spectral.is_bound,
             a_mesh_file=m.bound_spectral.a_mesh_file)

        # Persist — wrapped in try/except so a JSON write error is
        # visible in the log AND on screen, rather than silently
        # dropping the bind.
        try:
            self._save_measurements()
            _log(event="saved", path=self.MEASUREMENTS_FILE)
        except Exception as e:
            _log(event="save_failed", error=f"{type(e).__name__}: {e}")
            messagebox.showerror(
                "Save failed",
                f"Could not save the bound A(k, Eb) to JSON:\n{e}\n\n"
                f"Path: {self.MEASUREMENTS_FILE}",
            )
            return

        # Re-render the details panel so the user sees the new
        # status immediately (also re-reads from the assigned
        # object — the previous display is destroyed first).
        self._show_measurement_details(m)
        _log(event="re_rendered", is_bound=m.bound_spectral.is_bound)

        self.publish_event(EventType.MEASUREMENT_UPDATED,
                           {'measurement': m.to_dict()})
        _log(event="event_published")

    def _unbind_spectral(self) -> None:
        """Clear the bound A(k, Eb) on the selected measurement."""
        if self.selected_id is None or self.selected_id not in self.measurements:
            messagebox.showwarning(
                "No Selection",
                "Select a measurement first to unbind its A(k, Eb).",
            )
            return
        m = self.measurements[self.selected_id]
        if not m.bound_spectral.has_required_files() and not m.bound_spectral.is_bound:
            messagebox.showinfo(
                "Nothing to unbind",
                "Selected measurement has no bound A(k, Eb).",
            )
            return
        if not messagebox.askyesno(
            "Unbind A(k, Eb)",
            "Clear the A(k, Eb) binding on this measurement?\n"
            "(File paths will be removed.)",
        ):
            return
        from shared.models import BoundExternalSpectral
        m.bound_spectral = BoundExternalSpectral()
        self._save_measurements()
        self._show_measurement_details(m)
        self.publish_event(EventType.MEASUREMENT_UPDATED,
                           {'measurement': m.to_dict()})


class MeasurementDialog(tk.Toplevel):
    """Dialog for creating/editing a measurement."""

    def __init__(self, parent, title, measurement=None):
        super().__init__(parent)
        self.title(title)
        self.result = None
        self.measurement = measurement

        # Initialize manual input frame reference (will be set later in dialog setup)
        self._manual_input_frame = None

        # Get existing values or defaults
        mode = measurement.mode if measurement else 'simulation_lab'
        lp = measurement.light_params if measurement else None
        pp = measurement.params if measurement else None

        # Create canvas with scrollbar for scrolling
        self.canvas = tk.Canvas(self, height=600)
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.scrollable_frame = tk.Frame(self.canvas)

        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )

        self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=scrollbar.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        row = 0

        # === MODE SELECTION ===
        mode_frame = tk.LabelFrame(self.scrollable_frame, text="Mode", font=("Arial", 10, "bold"))
        mode_frame.pack(fill=tk.X, padx=10, pady=5)

        self.mode_var = tk.StringVar(value=mode)
        tk.Radiobutton(mode_frame, text="simulation_lab: 模拟真实实验", variable=self.mode_var,
                      value="simulation_lab", command=self._on_mode_change).pack(anchor=tk.W, padx=5)
        tk.Radiobutton(mode_frame, text="user_defined_range: 用户选择能动量范围", variable=self.mode_var,
                      value="user_defined_range", command=self._on_mode_change).pack(anchor=tk.W, padx=5)

        row += 1

        # === NAME ===
        name_frame = tk.Frame(self.scrollable_frame)
        name_frame.pack(fill=tk.X, padx=10, pady=5)
        tk.Label(name_frame, text="Name:").pack(side=tk.LEFT)
        self.name_var = tk.StringVar(value=measurement.name if measurement else "")
        tk.Entry(name_frame, textvariable=self.name_var, width=35).pack(side=tk.LEFT)

        # === MAPPING TYPE ===
        map_frame = tk.Frame(self.scrollable_frame)
        map_frame.pack(fill=tk.X, padx=10, pady=5)
        tk.Label(map_frame, text="Mapping Type:").pack(side=tk.LEFT)
        self.mapping_var = tk.StringVar(value=measurement.mapping_type if measurement else "mechanical")
        self.mapping_optionmenu = tk.OptionMenu(map_frame, self.mapping_var, "mechanical", "deflector")
        self.mapping_optionmenu.pack(side=tk.LEFT)

        # === LIGHT PARAMETERS SECTION ===
        light_frame = tk.LabelFrame(self.scrollable_frame, text="Light Parameters", font=("Arial", 10, "bold"))
        light_frame.pack(fill=tk.X, padx=10, pady=5)

        # Row in light frame
        lr = 0

        # Photon energy (hv)
        tk.Label(light_frame, text="Photon Energy (eV):").grid(row=lr, column=0, sticky=tk.W)
        self.hv_var = tk.DoubleVar(value=lp.hv if lp else 6.994)
        tk.Entry(light_frame, textvariable=self.hv_var, width=15).grid(row=lr, column=1)
        lr += 1

        # Work function
        tk.Label(light_frame, text="Work Function (eV):").grid(row=lr, column=0, sticky=tk.W)
        self.work_func_var = tk.DoubleVar(value=4.3)
        tk.Entry(light_frame, textvariable=self.work_func_var, width=15).grid(row=lr, column=1)
        lr += 1

        # Slit
        tk.Label(light_frame, text="Slit:").grid(row=lr, column=0, sticky=tk.W)
        self.slit_var = tk.StringVar(value=lp.slit if lp else "x")
        self.slit_optionmenu = tk.OptionMenu(light_frame, self.slit_var, "x", "y", "xy", command=self._on_slit_change)
        self.slit_optionmenu.grid(row=lr, column=1)
        lr += 1

        # Azimuth
        tk.Label(light_frame, text="Light Azimuth (°):").grid(row=lr, column=0, sticky=tk.W)
        self.azimuth_var = tk.DoubleVar(value=lp.light_azimuth if lp else -45.0)
        tk.Entry(light_frame, textvariable=self.azimuth_var, width=15).grid(row=lr, column=1)
        lr += 1

        # Elevation
        tk.Label(light_frame, text="Light Elevation (°):").grid(row=lr, column=0, sticky=tk.W)
        self.elevation_var = tk.DoubleVar(value=lp.light_elevation if lp else 0.0)
        tk.Entry(light_frame, textvariable=self.elevation_var, width=15).grid(row=lr, column=1)
        lr += 1

        # Roll
        tk.Label(light_frame, text="Light Roll (°):").grid(row=lr, column=0, sticky=tk.W)
        self.roll_var = tk.DoubleVar(value=lp.light_roll if lp else 0.0)
        tk.Entry(light_frame, textvariable=self.roll_var, width=15).grid(row=lr, column=1)
        lr += 1

        # Polarization
        tk.Label(light_frame, text="Polarization:").grid(row=lr, column=0, sticky=tk.W)
        self.pol_var = tk.StringVar(value=lp.light_polType if lp else "P")
        tk.OptionMenu(light_frame, self.pol_var, "S", "P", "CL", "CR", "EP", "UP", "ISO").grid(row=lr, column=1)
        lr += 1

        # Pol Chi
        tk.Label(light_frame, text="Pol Chi (°):").grid(row=lr, column=0, sticky=tk.W)
        self.pol_chi_var = tk.DoubleVar(value=lp.Pol_Chi if lp else 45.0)
        tk.Entry(light_frame, textvariable=self.pol_chi_var, width=15).grid(row=lr, column=1)
        lr += 1

        # Pol Delta
        tk.Label(light_frame, text="Pol Delta (°):").grid(row=lr, column=0, sticky=tk.W)
        self.pol_delta_var = tk.DoubleVar(value=lp.Pol_delta if lp else 90.0)
        tk.Entry(light_frame, textvariable=self.pol_delta_var, width=15).grid(row=lr, column=1)
        lr += 1

        # === SIMULATION_LAB MODE SECTION ===
        self.simulation_frame = tk.LabelFrame(self.scrollable_frame, text="Simulation Lab Parameters",
                                              font=("Arial", 10, "bold"))
        self.simulation_frame.pack(fill=tk.X, padx=10, pady=5)

        sr = 0

        # Omega
        tk.Label(self.simulation_frame, text="Omega (°):").grid(row=sr, column=0, sticky=tk.W)
        self.omega_var = tk.DoubleVar(value=lp.omega if lp else 0.0)
        tk.Entry(self.simulation_frame, textvariable=self.omega_var, width=15).grid(row=sr, column=1)
        sr += 1

        # Theta
        tk.Label(self.simulation_frame, text="Theta (°):").grid(row=sr, column=0, sticky=tk.W)
        self.theta_var = tk.DoubleVar(value=lp.theta if lp else 0.0)
        tk.Entry(self.simulation_frame, textvariable=self.theta_var, width=15).grid(row=sr, column=1)
        sr += 1

        # Phi
        tk.Label(self.simulation_frame, text="Phi (°):").grid(row=sr, column=0, sticky=tk.W)
        self.phi_var = tk.DoubleVar(value=lp.phi if lp else 0.0)
        tk.Entry(self.simulation_frame, textvariable=self.phi_var, width=15).grid(row=sr, column=1)
        sr += 1

        # Angle range
        tk.Label(self.simulation_frame, text="Angle Start (°):").grid(row=sr, column=0, sticky=tk.W)
        self.angle_start_var = tk.DoubleVar(value=pp.angle_start if pp else -15.0)
        tk.Entry(self.simulation_frame, textvariable=self.angle_start_var, width=15).grid(row=sr, column=1)
        sr += 1

        tk.Label(self.simulation_frame, text="Angle End (°):").grid(row=sr, column=0, sticky=tk.W)
        self.angle_end_var = tk.DoubleVar(value=pp.angle_end if pp else 15.0)
        tk.Entry(self.simulation_frame, textvariable=self.angle_end_var, width=15).grid(row=sr, column=1)
        sr += 1

        tk.Label(self.simulation_frame, text="Angle Step (°):").grid(row=sr, column=0, sticky=tk.W)
        self.angle_step_var = tk.DoubleVar(value=pp.angle_step if pp else 1.0)
        tk.Entry(self.simulation_frame, textvariable=self.angle_step_var, width=15).grid(row=sr, column=1)
        sr += 1

        # Eb range (Binding Energy)
        tk.Label(self.simulation_frame, text="Eb Start (eV):").grid(row=sr, column=0, sticky=tk.W)
        self.eb_start_var = tk.DoubleVar(value=pp.Eb_start if pp else -1.0)
        tk.Entry(self.simulation_frame, textvariable=self.eb_start_var, width=15).grid(row=sr, column=1)
        sr += 1

        tk.Label(self.simulation_frame, text="Eb End (eV):").grid(row=sr, column=0, sticky=tk.W)
        self.eb_end_var = tk.DoubleVar(value=pp.Eb_end if pp else 0.1)
        tk.Entry(self.simulation_frame, textvariable=self.eb_end_var, width=15).grid(row=sr, column=1)
        sr += 1

        tk.Label(self.simulation_frame, text="Eb Step (eV):").grid(row=sr, column=0, sticky=tk.W)
        self.eb_step_var = tk.DoubleVar(value=pp.Eb_step if pp else 0.01)
        tk.Entry(self.simulation_frame, textvariable=self.eb_step_var, width=15).grid(row=sr, column=1)
        sr += 1

        # Slit Angle
        tk.Label(self.simulation_frame, text="Slit Angle (deg):").grid(row=sr, column=0, sticky=tk.W)
        self.slit_angle_var = tk.DoubleVar(value=pp.slit_angle if pp and hasattr(pp, 'slit_angle') else 30.0)
        tk.Entry(self.simulation_frame, textvariable=self.slit_angle_var, width=15).grid(row=sr, column=1)
        sr += 1

        # MCP Pixels
        tk.Label(self.simulation_frame, text="MCP Pixels:").grid(row=sr, column=0, sticky=tk.W)
        self.mcp_pixels_var = tk.IntVar(value=measurement.mcp_pixels if measurement else 100)
        tk.Entry(self.simulation_frame, textvariable=self.mcp_pixels_var, width=15).grid(row=sr, column=1)
        sr += 1

        # === USER_DEFINED_RANGE MODE SECTION ===
        self.user_range_frame = tk.LabelFrame(self.scrollable_frame, text="User Defined K-Range Parameters",
                                              font=("Arial", 10, "bold"))
        self.user_range_frame.pack(fill=tk.X, padx=10, pady=5)

        # Manual K-range inputs (hidden when external data mode is selected)
        self._manual_input_frame = tk.Frame(self.user_range_frame)
        self._manual_input_frame.pack(fill=tk.X, padx=5, pady=5)

        ur = 0

        # Kx range
        tk.Label(self._manual_input_frame, text="Kx Min (Å⁻¹):").grid(row=ur, column=0, sticky=tk.W)
        self.kx_min_var = tk.DoubleVar(value=-1.0)
        tk.Entry(self._manual_input_frame, textvariable=self.kx_min_var, width=15).grid(row=ur, column=1)
        ur += 1

        tk.Label(self._manual_input_frame, text="Kx Max (Å⁻¹):").grid(row=ur, column=0, sticky=tk.W)
        self.kx_max_var = tk.DoubleVar(value=1.0)
        tk.Entry(self._manual_input_frame, textvariable=self.kx_max_var, width=15).grid(row=ur, column=1)
        ur += 1

        tk.Label(self._manual_input_frame, text="Kx Step (Å⁻¹):").grid(row=ur, column=0, sticky=tk.W)
        self.kx_step_var = tk.DoubleVar(value=0.05)
        tk.Entry(self._manual_input_frame, textvariable=self.kx_step_var, width=15).grid(row=ur, column=1)
        ur += 1

        # Ky range
        tk.Label(self._manual_input_frame, text="Ky Min (Å⁻¹):").grid(row=ur, column=0, sticky=tk.W)
        self.ky_min_var = tk.DoubleVar(value=-1.0)
        tk.Entry(self._manual_input_frame, textvariable=self.ky_min_var, width=15).grid(row=ur, column=1)
        ur += 1

        tk.Label(self._manual_input_frame, text="Ky Max (Å⁻¹):").grid(row=ur, column=0, sticky=tk.W)
        self.ky_max_var = tk.DoubleVar(value=1.0)
        tk.Entry(self._manual_input_frame, textvariable=self.ky_max_var, width=15).grid(row=ur, column=1)
        ur += 1

        tk.Label(self._manual_input_frame, text="Ky Step (Å⁻¹):").grid(row=ur, column=0, sticky=tk.W)
        self.ky_step_var = tk.DoubleVar(value=0.05)
        tk.Entry(self._manual_input_frame, textvariable=self.ky_step_var, width=15).grid(row=ur, column=1)
        ur += 1

        # Eb range
        tk.Label(self._manual_input_frame, text="Eb Start (eV):").grid(row=ur, column=0, sticky=tk.W)
        self.user_eb_start_var = tk.DoubleVar(value=-1.0)
        tk.Entry(self._manual_input_frame, textvariable=self.user_eb_start_var, width=15).grid(row=ur, column=1)
        ur += 1

        tk.Label(self._manual_input_frame, text="Eb End (eV):").grid(row=ur, column=0, sticky=tk.W)
        self.user_eb_end_var = tk.DoubleVar(value=0.1)
        tk.Entry(self._manual_input_frame, textvariable=self.user_eb_end_var, width=15).grid(row=ur, column=1)
        ur += 1

        tk.Label(self._manual_input_frame, text="Eb Step (eV):").grid(row=ur, column=0, sticky=tk.W)
        self.user_eb_step_var = tk.DoubleVar(value=0.01)
        tk.Entry(self._manual_input_frame, textvariable=self.user_eb_step_var, width=15).grid(row=ur, column=1)
        ur += 1

        # === EXTERNAL DATA SECTION ===
        ext_data_frame = tk.LabelFrame(self.user_range_frame, text="External Data Import",
                                        font=("Arial", 9, "bold"))
        ext_data_frame.pack(fill=tk.X, padx=5, pady=5)

        # Data type selector
        tk.Label(ext_data_frame, text="Data Source:").grid(row=0, column=0, sticky=tk.W)
        self.ext_data_type_var = tk.StringVar(value="none")
        ext_type_menu = tk.OptionMenu(ext_data_frame, self.ext_data_type_var,
                                      "none", "direct_kxkykzk", "kxky_energy", "vasp_pband",
                                      command=self._on_ext_data_type_change)
        ext_type_menu.grid(row=0, column=1, sticky=tk.W)
        self._mode_label = tk.Label(ext_data_frame, text="(手动输入模式)")
        self._mode_label.grid(row=0, column=2, sticky=tk.W)
        tk.Label(ext_data_frame, text="").grid(row=0, column=3, sticky=tk.W)

        # VASP PBAND file input (shown when type == vasp_pband) - rows 1-2
        tk.Label(ext_data_frame, text="VASP PBAND File:").grid(row=1, column=0, sticky=tk.W)
        self.vasp_file_var = tk.StringVar()
        tk.Entry(ext_data_frame, textvariable=self.vasp_file_var, width=25).grid(row=1, column=1)
        tk.Button(ext_data_frame, text="Browse...", command=self._browse_vasp_file).grid(row=1, column=2)

        tk.Label(ext_data_frame, text="Atom N:").grid(row=2, column=0, sticky=tk.W)
        self.vasp_atom_n_var = tk.IntVar(value=4)
        tk.Entry(ext_data_frame, textvariable=self.vasp_atom_n_var, width=10).grid(row=2, column=1)

        # KxKyKz file inputs (shown when type == direct_kxkykzk) - rows 10-13
        tk.Label(ext_data_frame, text="KxKyKz File:").grid(row=10, column=0, sticky=tk.W)
        self.kxkykz_file_var = tk.StringVar()
        tk.Entry(ext_data_frame, textvariable=self.kxkykz_file_var, width=25).grid(row=10, column=1)
        tk.Button(ext_data_frame, text="Browse...", command=self._browse_kxkykz_file).grid(row=10, column=2)
        self._format_var = tk.StringVar(value="txt")
        tk.Radiobutton(ext_data_frame, text="txt", variable=self._format_var, value="txt").grid(row=10, column=3)
        tk.Radiobutton(ext_data_frame, text="csv", variable=self._format_var, value="csv").grid(row=10, column=4)
        tk.Radiobutton(ext_data_frame, text="npy", variable=self._format_var, value="npy").grid(row=10, column=5)

        tk.Label(ext_data_frame, text="Orbital Vector File:").grid(row=11, column=0, sticky=tk.W)
        self.orbital_vector_file_var = tk.StringVar()
        tk.Entry(ext_data_frame, textvariable=self.orbital_vector_file_var, width=25).grid(row=11, column=1)
        tk.Button(ext_data_frame, text="Browse...", command=self._browse_orbital_vector_file).grid(row=11, column=2)

        tk.Label(ext_data_frame, text="Orbital Basis File:").grid(row=12, column=0, sticky=tk.W)
        self.orbital_basis_file_var = tk.StringVar()
        tk.Entry(ext_data_frame, textvariable=self.orbital_basis_file_var, width=25).grid(row=12, column=1)
        tk.Button(ext_data_frame, text="Browse...", command=self._browse_orbital_basis_file).grid(row=12, column=2)

        # KxKyEb file inputs (shown when type == kxky_energy) - rows 20-22
        tk.Label(ext_data_frame, text="KxKyEb File:").grid(row=20, column=0, sticky=tk.W)
        self.kxkyeb_file_var = tk.StringVar()
        tk.Entry(ext_data_frame, textvariable=self.kxkyeb_file_var, width=25).grid(row=20, column=1)
        tk.Button(ext_data_frame, text="Browse...", command=self._browse_kxkyeb_file).grid(row=20, column=2)
        self._kxkyeb_format_var = tk.StringVar(value="txt")
        tk.Radiobutton(ext_data_frame, text="txt", variable=self._kxkyeb_format_var, value="txt").grid(row=20, column=3)
        tk.Radiobutton(ext_data_frame, text="csv", variable=self._kxkyeb_format_var, value="csv").grid(row=20, column=4)
        tk.Radiobutton(ext_data_frame, text="npy", variable=self._kxkyeb_format_var, value="npy").grid(row=20, column=5)

        tk.Label(ext_data_frame, text="Has Intensity:").grid(row=21, column=0, sticky=tk.W)
        self.has_intensity_var = tk.BooleanVar(value=False)
        tk.Checkbutton(ext_data_frame, variable=self.has_intensity_var).grid(row=21, column=1, sticky=tk.W)

        tk.Label(ext_data_frame, text="Orbital Vector File:").grid(row=22, column=0, sticky=tk.W)
        self.kxkyeb_orbital_vector_var = tk.StringVar()
        tk.Entry(ext_data_frame, textvariable=self.kxkyeb_orbital_vector_var, width=25).grid(row=22, column=1)
        tk.Button(ext_data_frame, text="Browse...", command=self._browse_kxkyeb_orbital_vector).grid(row=22, column=2)

        tk.Label(ext_data_frame, text="Orbital Basis File:").grid(row=23, column=0, sticky=tk.W)
        self.kxkyeb_orbital_basis_var = tk.StringVar()
        tk.Entry(ext_data_frame, textvariable=self.kxkyeb_orbital_basis_var, width=25).grid(row=23, column=1)
        tk.Button(ext_data_frame, text="Browse...", command=self._browse_kxkyeb_orbital_basis).grid(row=23, column=2)

        # Store references for show/hide
        self._ext_data_frame = ext_data_frame
        self._ext_file_widgets = {
            'vasp': [],  # VASP widgets
            'kxkykzk': [],  # KxKyKz widgets
            'kxky_energy': [],  # KxKy+Energy widgets
        }

        # === BUTTONS ===
        btn_frame = tk.Frame(self.scrollable_frame)
        btn_frame.pack(pady=15)
        tk.Button(btn_frame, text="OK", command=self._on_ok, width=10, bg="#4CAF50", fg="white").pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Cancel", command=self.destroy, width=10).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Help", command=self._show_help, width=10).pack(side=tk.LEFT, padx=5)

        # Set initial visibility based on mode
        self._on_mode_change()

        self.grab_set()
        self.wait_window()

    def _on_mode_change(self):
        """Show/hide mode-specific sections based on selection."""
        mode = self.mode_var.get()
        if mode == "simulation_lab":
            self.simulation_frame.pack(fill=tk.X, padx=10, pady=5)
            self.user_range_frame.pack_forget()
            # Enable slit and mapping type selections (if widgets exist)
            if hasattr(self, 'slit_optionmenu'):
                self.slit_optionmenu.config(state='normal')
            if hasattr(self, 'mapping_optionmenu'):
                self._update_mapping_menu_state()
        else:  # user_defined_range
            self.simulation_frame.pack_forget()
            self.user_range_frame.pack(fill=tk.X, padx=10, pady=5)
            # For user_defined_range: slit enabled, mapping type forced to 'deflector'
            if hasattr(self, 'slit_optionmenu'):
                self.slit_optionmenu.config(state='normal')
            if hasattr(self, 'mapping_optionmenu'):
                self.mapping_var.set('deflector')
                menu = self.mapping_optionmenu['menu']
                menu.delete(0, 'end')
                menu.add_command(label='deflector', command=lambda: self.mapping_var.set('deflector'))

    def _on_slit_change(self, *args):
        """Handle slit selection change - disable mechanical mode when slit='xy'."""
        slit = self.slit_var.get()
        if slit == 'xy':
            # Disable mechanical mapping type for slit xy
            self.mapping_var.set('deflector')
            menu = self.mapping_optionmenu['menu']
            menu.delete(0, 'end')
            menu.add_command(label='deflector', command=lambda: self.mapping_var.set('deflector'))
        else:
            # Restore both mechanical and deflector options
            menu = self.mapping_optionmenu['menu']
            menu.delete(0, 'end')
            menu.add_command(label='mechanical', command=lambda: self.mapping_var.set('mechanical'))
            menu.add_command(label='deflector', command=lambda: self.mapping_var.set('deflector'))
            self._update_mapping_menu_state()

    def _update_mapping_menu_state(self):
        """Update mapping type menu state based on slit selection."""
        slit = self.slit_var.get()
        if slit == 'xy':
            self.mapping_optionmenu.config(state='disabled')
        else:
            self.mapping_optionmenu.config(state='normal')

    def _show_help(self):
        """Show help dialog with parameter explanations based on current mode."""
        mode = self.mode_var.get()
        data_type = self.ext_data_type_var.get() if hasattr(self, 'ext_data_type_var') else "none"

        help_text = ""

        if mode == "simulation_lab":
            help_text = """=== Simulation Lab Mode ===

此模式下，系统模拟真实ARPES实验设置，通过机械转角或偏转电压扫描动量空间。

【光源参数】
- hv (光子能量, eV): 光子能量，如6.994 eV对应Al Kα
- light_azimuth (方位角, °): 光入射方位角
- light_elevation (仰角, °): 光入射仰角
- light_roll (翻滚角, °): 光的roll角
- light_polType (偏振类型): S/P/CL/CR/EP/UP/ISO
- Pol_Chi, Pol_delta: 椭圆偏振参数
- slit (狭缝): x/y/xy - 决定动量扫描维度
- omega, theta, phi: 样品转角

【Mapping参数】
- angle_start/end/step: 机械转角范围 (用于slit=x或y)
- deflect_start/end/step: 偏转角范围 (用于slit=xy)
- Eb_start/end/step: 结合能范围
- work_func: 功函数 (用于计算Ekin)
- slit_angle: 狭缝接受角

【MCP像素】
- mcp_pixels: MCP探测器像素数，决定分辨率"""
        elif mode == "user_defined_range":
            if data_type == "none":
                help_text = """=== User Defined Range Mode (手动输入) ===

此模式下，用户直接指定Kx/Ky/Kz动量空间范围和能量范围。

【手动K-Range参数】
- Kx Min/Max/Step (Å⁻¹): Kx方向动量范围和步长
- Ky Min/Max/Step (Å⁻¹): Ky方向动量范围和步长
- Eb Start/End/Step (eV): 结合能范围

【计算规则】
- Kz通过能量守恒计算: Kz = sqrt(Kmax² - Kx² - Ky²)
- Kmax = 0.5123 × sqrt(Ekin), Ekin = hv - work_func - Eb
- 数据形状: (Ky_steps, Kx_steps)

【注意】
当选择外部数据导入模式时，手动输入区域将被隐藏。"""
            elif data_type == "vasp_pband":
                help_text = """=== External Data Mode: VASP PBAND ===

此模式直接读取VASP计算的PBAND文件，获取动量和轨道信息。

【文件要求】
- VASP PBAND文件: 包含Kx, Ky, Kz, KK, E, 和9个轨道成分
- 列顺序: Kx|Ky|Kz|KK|E|s|py|pz|px|dxy|dyz|dz2|dxz|dx2-y2
- 格式: 空格分隔的文本文件

【轨道基底】
- 默认使用4s, 4py, 4pz, 4px, 4dxy, 4dyz, 4dz2, 4dxz, 4dx2-y2
- 可通过Atom N参数指定主量子数

【数据形状】
- 轨道成分数组: (N_points, 9)
- 每个点的轨道权重直接用于矩阵元计算"""
            elif data_type == "direct_kxkykzk":
                help_text = """=== External Data Mode: Direct KxKyKz ===

此模式允许用户分别提供动量空间坐标和轨道成分数据。

【文件1: KxKyKz File】
- 内容: 每个数据点的Kx, Ky, Kz坐标
- 形状: (N, 3) - N个数据点，3列(Kx,Ky,Kz)
- 单位: Å⁻¹
- 格式: txt(空格分隔)/csv(逗号分隔)/npy(NumPy数组)

【文件2: Orbital Vector File】
- 内容: 每个动量点的轨道成分权重
- 形状: (N, M) - N与KxKyKz文件一致，M为轨道数
- 列顺序对应轨道基底，可选自定义
- 默认顺序: s, py, pz, px, dxy, dyz, dz2, dxz, dx2-y2

【文件3: Orbital Basis File (可选)】
- 内容: 轨道基底名称，每行一个
- 示例: 4s, 4py, 4pz, 4px, 4dxy, 4dyz, 4dz2, 4dxz, 4dx2-y2
- 如不提供，使用默认VASP PBAND顺序

【格式选择】
- txt: 空格分隔
- csv: 逗号分隔
- npy: NumPy .npy文件"""
            elif data_type == "kxky_energy":
                help_text = """=== External Data Mode: KxKy + Energy ===

此模式提供Kx/Ky平面坐标，结合能量数据通过能量守恒计算Kz。

【文件1: KxKy File】
- 内容: 每个数据点的Kx, Ky坐标
- 形状: (N, 2) - N个数据点，2列(Kx,Ky)
- 单位: Å⁻¹
- 格式: txt/csv/npy

【文件2: Energy File (Eb)】
- 内容: 每个点的结合能(binding energy)
- 形状: (N,) 或 (N,1) 或 (Nx, Ny) - 支持多种形状
- 单位: eV (应为负值，如-0.5 eV)
- 格式: txt/csv/npy

【能量守恒计算Kz】
- Ekin = hv - work_func - Eb
- K² = (0.5123)² × Ekin
- Kz = sqrt(max(0, K² - Kx² - Ky²))

【数据一致性】
- KxKy文件提供(N,)形状时，Eb也应为(N,)
- KxKy文件为(Nx,Ny)网格时，Eb可对应(Nx,Ny)"""
        # Show help dialog
        help_win = tk.Toplevel(self)
        help_win.title("Help - Measurement Parameters")
        help_win.geometry("700x500")

        text_widget = tk.Text(help_win, wrap=tk.WORD, width=80, height=25)
        scrollbar = tk.Scrollbar(help_win, command=text_widget.yview)
        text_widget.configure(yscrollcommand=scrollbar.set)
        text_widget.insert("1.0", help_text if help_text else "No help available for this configuration.")
        text_widget.config(state='disabled')

        text_widget.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y, pady=10)

        tk.Button(help_win, text="Close", command=help_win.destroy, width=10).pack(pady=5)

    def _on_ext_data_type_change(self, *args):
        """Show/hide external file inputs based on data type selection."""
        data_type = self.ext_data_type_var.get()
        ext_frame = self._ext_data_frame

        # Update mode label based on data type
        if data_type == "none":
            self._mode_label.configure(text="(手动输入模式)")
        else:
            self._mode_label.configure(text="(外部输入)")

        # First hide all file input rows
        for row in [1, 2, 10, 11, 12, 13, 20, 21, 22, 23]:
            for col in range(6):
                w = ext_frame.grid_slaves(row=row, column=col)
                for widget in w:
                    widget.grid_forget()

        # Enable/disable manual inputs based on data type
        if data_type == "none":
            # Manual input mode - enable manual K-range inputs
            if self._manual_input_frame:
                self._manual_input_frame.pack(fill=tk.X, padx=5, pady=5)
                for child in self._manual_input_frame.winfo_children():
                    if hasattr(child, 'config'):
                        try:
                            child.config(state='normal')
                        except:
                            pass
        else:
            # External data mode - disable manual K-range inputs
            if self._manual_input_frame:
                self._manual_input_frame.pack_forget()

        if data_type == "vasp_pband":
            # Show: VASP file row (row 1), Atom N row (row 2)
            tk.Label(ext_frame, text="VASP PBAND File:").grid(row=1, column=0, sticky=tk.W)
            self.vasp_file_var = tk.StringVar()
            tk.Entry(ext_frame, textvariable=self.vasp_file_var, width=25).grid(row=1, column=1)
            tk.Button(ext_frame, text="Browse...", command=self._browse_vasp_file).grid(row=1, column=2)

            tk.Label(ext_frame, text="Atom N:").grid(row=2, column=0, sticky=tk.W)
            self.vasp_atom_n_var = tk.IntVar(value=4)
            tk.Entry(ext_frame, textvariable=self.vasp_atom_n_var, width=10).grid(row=2, column=1)

        elif data_type == "direct_kxkykzk":
            # Show: KxKyKz row 10, Orbital Vector row 11, Orbital Basis row 12, format buttons
            tk.Label(ext_frame, text="KxKyKz File:").grid(row=10, column=0, sticky=tk.W)
            self.kxkykz_file_var = tk.StringVar()
            tk.Entry(ext_frame, textvariable=self.kxkykz_file_var, width=25).grid(row=10, column=1)
            tk.Button(ext_frame, text="Browse...", command=self._browse_kxkykz_file).grid(row=10, column=2)
            self._format_var = tk.StringVar(value="txt")
            tk.Radiobutton(ext_frame, text="txt", variable=self._format_var, value="txt").grid(row=10, column=3)
            tk.Radiobutton(ext_frame, text="csv", variable=self._format_var, value="csv").grid(row=10, column=4)
            tk.Radiobutton(ext_frame, text="npy", variable=self._format_var, value="npy").grid(row=10, column=5)

            tk.Label(ext_frame, text="Orbital Vector File:").grid(row=11, column=0, sticky=tk.W)
            self.orbital_vector_file_var = tk.StringVar()
            tk.Entry(ext_frame, textvariable=self.orbital_vector_file_var, width=25).grid(row=11, column=1)
            tk.Button(ext_frame, text="Browse...", command=self._browse_orbital_vector_file).grid(row=11, column=2)

            tk.Label(ext_frame, text="Orbital Basis File:").grid(row=12, column=0, sticky=tk.W)
            self.orbital_basis_file_var = tk.StringVar()
            tk.Entry(ext_frame, textvariable=self.orbital_basis_file_var, width=25).grid(row=12, column=1)
            tk.Button(ext_frame, text="Browse...", command=self._browse_orbital_basis_file).grid(row=12, column=2)

        elif data_type == "kxky_energy":
            # Show: KxKyEb row 20, Has Intensity row 21, Orbital Vector row 22, Orbital Basis row 23
            tk.Label(ext_frame, text="KxKyEb File:").grid(row=20, column=0, sticky=tk.W)
            self.kxkyeb_file_var = tk.StringVar()
            tk.Entry(ext_frame, textvariable=self.kxkyeb_file_var, width=25).grid(row=20, column=1)
            tk.Button(ext_frame, text="Browse...", command=self._browse_kxkyeb_file).grid(row=20, column=2)
            self._kxkyeb_format_var = tk.StringVar(value="txt")
            tk.Radiobutton(ext_frame, text="txt", variable=self._kxkyeb_format_var, value="txt").grid(row=20, column=3)
            tk.Radiobutton(ext_frame, text="csv", variable=self._kxkyeb_format_var, value="csv").grid(row=20, column=4)
            tk.Radiobutton(ext_frame, text="npy", variable=self._kxkyeb_format_var, value="npy").grid(row=20, column=5)

            tk.Label(ext_frame, text="Has Intensity:").grid(row=21, column=0, sticky=tk.W)
            self.has_intensity_var = tk.BooleanVar(value=False)
            tk.Checkbutton(ext_frame, variable=self.has_intensity_var).grid(row=21, column=1, sticky=tk.W)

            tk.Label(ext_frame, text="Orbital Vector File:").grid(row=22, column=0, sticky=tk.W)
            self.kxkyeb_orbital_vector_var = tk.StringVar()
            tk.Entry(ext_frame, textvariable=self.kxkyeb_orbital_vector_var, width=25).grid(row=22, column=1)
            tk.Button(ext_frame, text="Browse...", command=self._browse_kxkyeb_orbital_vector).grid(row=22, column=2)

            tk.Label(ext_frame, text="Orbital Basis File:").grid(row=23, column=0, sticky=tk.W)
            self.kxkyeb_orbital_basis_var = tk.StringVar()
            tk.Entry(ext_frame, textvariable=self.kxkyeb_orbital_basis_var, width=25).grid(row=23, column=1)
            tk.Button(ext_frame, text="Browse...", command=self._browse_kxkyeb_orbital_basis).grid(row=23, column=2)

    def _browse_vasp_file(self):
        path = tk.filedialog.askopenfilename(filetypes=[("Text files", "*.txt"), ("NPY files", "*.npy"), ("All files", "*.*")])
        if path:
            self.vasp_file_var.set(path)

    def _browse_kxkykz_file(self):
        path = tk.filedialog.askopenfilename(filetypes=[("Text files", "*.txt"), ("CSV files", "*.csv"), ("NPY files", "*.npy"), ("All files", "*.*")])
        if path:
            self.kxkykz_file_var.set(path)

    def _browse_orbital_vector_file(self):
        path = tk.filedialog.askopenfilename(filetypes=[("Text files", "*.txt"), ("CSV files", "*.csv"), ("NPY files", "*.npy"), ("All files", "*.*")])
        if path:
            self.orbital_vector_file_var.set(path)

    def _browse_orbital_basis_file(self):
        path = tk.filedialog.askopenfilename(filetypes=[("Text files", "*.txt"), ("All files", "*.*")])
        if path:
            self.orbital_basis_file_var.set(path)

    def _browse_kxkyeb_file(self):
        path = tk.filedialog.askopenfilename(filetypes=[("Text files", "*.txt"), ("CSV files", "*.csv"), ("NPY files", "*.npy"), ("All files", "*.*")])
        if path:
            self.kxkyeb_file_var.set(path)

    def _browse_kxkyeb_orbital_vector(self):
        path = tk.filedialog.askopenfilename(filetypes=[("Text files", "*.txt"), ("CSV files", "*.csv"), ("NPY files", "*.npy"), ("All files", "*.*")])
        if path:
            self.kxkyeb_orbital_vector_var.set(path)

    def _browse_kxkyeb_orbital_basis(self):
        path = tk.filedialog.askopenfilename(filetypes=[("Text files", "*.txt"), ("All files", "*.*")])
        if path:
            self.kxkyeb_orbital_basis_var.set(path)

    def _on_ok(self) -> None:
        mode = self.mode_var.get()

        if mode == "simulation_lab":
            params = {
                'angle_start': self.angle_start_var.get(),
                'angle_end': self.angle_end_var.get(),
                'angle_step': self.angle_step_var.get(),
                'deflect_start': -12.0,
                'deflect_end': 12.0,
                'deflect_step': 1.0,
                'Eb_start': self.eb_start_var.get(),
                'Eb_end': self.eb_end_var.get(),
                'Eb_step': self.eb_step_var.get(),
                'work_func': self.work_func_var.get(),
                'slit_angle': self.slit_angle_var.get(),
            }
            light_params = {
                'hv': self.hv_var.get(),
                'light_azimuth': self.azimuth_var.get(),
                'light_elevation': self.elevation_var.get(),
                'light_roll': self.roll_var.get(),
                'light_polType': self.pol_var.get(),
                'Pol_Chi': self.pol_chi_var.get(),
                'Pol_delta': self.pol_delta_var.get(),
                'slit': self.slit_var.get(),
                'omega': self.omega_var.get(),
                'theta': self.theta_var.get(),
                'phi': self.phi_var.get(),
            }
            mcp_pixels = self.mcp_pixels_var.get()
        else:  # user_defined_range
            data_type = self.ext_data_type_var.get()
            params = {
                'angle_start': self.kx_min_var.get(),
                'angle_end': self.kx_max_var.get(),
                'angle_step': self.kx_step_var.get(),
                'deflect_start': self.ky_min_var.get(),
                'deflect_end': self.ky_max_var.get(),
                'deflect_step': self.ky_step_var.get(),
                'Eb_start': self.user_eb_start_var.get(),
                'Eb_end': self.user_eb_end_var.get(),
                'Eb_step': self.user_eb_step_var.get(),
                'work_func': self.work_func_var.get(),
                'slit_angle': self.slit_angle_var.get(),
            }
            light_params = {
                'hv': self.hv_var.get(),
                'light_azimuth': self.azimuth_var.get(),
                'light_elevation': self.elevation_var.get(),
                'light_roll': self.roll_var.get(),
                'light_polType': self.pol_var.get(),
                'Pol_Chi': self.pol_chi_var.get(),
                'Pol_delta': self.pol_delta_var.get(),
                'slit': self.slit_var.get(),
                'omega': 0.0,  # not used in user_defined_range
                'theta': 0.0,  # not used in user_defined_range
                'phi': 0.0,   # not used in user_defined_range
            }
            mcp_pixels = self.mcp_pixels_var.get()
            # External data params for user_defined_range
            external_params = {
                'data_mode': data_type,
                'kxkykz_file': self.kxkykz_file_var.get() if data_type == "direct_kxkykzk" else None,
                'kxkykz_format': self._format_var.get() if data_type == "direct_kxkykzk" else "txt",
                'orbital_vector_file': self.orbital_vector_file_var.get() if data_type == "direct_kxkykzk" else None,
                'orbital_vector_format': self._format_var.get() if data_type == "direct_kxkykzk" else "txt",
                'orbital_basis_file': self.orbital_basis_file_var.get() if data_type == "direct_kxkykzk" else None,
                'kxkyeb_file': self.kxkyeb_file_var.get() if data_type == "kxky_energy" else None,
                'kxkyeb_format': self._kxkyeb_format_var.get() if data_type == "kxky_energy" else "txt",
                'has_intensity': self.has_intensity_var.get() if data_type == "kxky_energy" else False,
                'kxkyeb_orbital_vector_file': self.kxkyeb_orbital_vector_var.get() if data_type == "kxky_energy" else None,
                'kxkyeb_orbital_basis_file': self.kxkyeb_orbital_basis_var.get() if data_type == "kxky_energy" else None,
                'vasp_pband_file': self.vasp_file_var.get() if data_type == "vasp_pband" else None,
                'vasp_atom_n': self.vasp_atom_n_var.get() if data_type == "vasp_pband" else 1,
            }

        self.result = {
            'name': self.name_var.get(),
            'mode': mode,
            'mapping_type': self.mapping_var.get(),
            'params': params,
            'light_params': light_params,
            'external_params': external_params,
            'mcp_pixels': mcp_pixels,
        }
        self.destroy()


class BindMeshDialog(tk.Toplevel):
    """Dialog for binding (Kx, Ky, Eb, Intensity[, Orbital_vec, Basis]) mesh
    files to a measurement.

    Behaviour:
        - User picks file paths + per-file format (npy / npz / txt / csv).
        - "Validate" runs the shape-consistency check in mesh_loader and
          shows the result + grid sizes in a status label.
        - "OK" is only enabled once validation has succeeded. On OK the
          dialog sets ``self.result`` to a populated BoundExternalMesh
          (the caller writes it back onto the measurement).
        - "Cancel" closes the dialog with ``self.result = None``.
    """

    def __init__(self, parent, title, initial_mesh=None):
        super().__init__(parent)
        self.title(title)
        self.result = None

        # Working copy so we can mutate freely without touching the
        # caller's mesh until OK is pressed.
        from shared.models import BoundExternalMesh
        self.mesh = BoundExternalMesh.from_dict(
            initial_mesh.to_dict() if initial_mesh else {}
        )
        self._validated = False

        # ----- Layout -----
        # Single window with a scrollable form.
        self.geometry("640x540")
        outer = tk.Frame(self)
        outer.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)
        self.canvas = tk.Canvas(outer, borderwidth=0, highlightthickness=0)
        sb = ttk.Scrollbar(outer, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=sb.set)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        form = tk.Frame(self.canvas)
        self.canvas.create_window((0, 0), window=form, anchor="nw")
        form.bind("<Configure>",
                  lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))

        # ---- Required section ----
        req = tk.LabelFrame(form, text="Required meshes", font=("Arial", 10, "bold"))
        req.pack(fill=tk.X, padx=4, pady=(4, 6))

        self.kx_var = self._add_file_row(req, "Kx mesh",  self.mesh.kx_mesh_file,  self.mesh.kx_mesh_format,  "kx")
        self.ky_var = self._add_file_row(req, "Ky mesh",  self.mesh.ky_mesh_file,  self.mesh.ky_mesh_format,  "ky")
        self.eb_var = self._add_file_row(req, "Eb mesh",  self.mesh.eb_mesh_file,  self.mesh.eb_mesh_format,  "eb")
        self.it_var = self._add_file_row(req, "Intensity mesh", self.mesh.intensity_mesh_file, self.mesh.intensity_mesh_format, "intensity")

        # ---- Optional section ----
        opt = tk.LabelFrame(form, text="Optional meshes", font=("Arial", 10, "bold"))
        opt.pack(fill=tk.X, padx=4, pady=(0, 6))
        self.ov_var = self._add_file_row(opt, "Orbital-vec mesh", self.mesh.orbital_vec_mesh_file, self.mesh.orbital_vec_mesh_format, "orbvec")
        self.ob_var = self._add_file_row(opt, "Orbital basis labels (text)", self.mesh.orbital_vec_basis_file, "txt", "basis")

        # ---- Interpolation method (Step 9) ----
        interp = tk.LabelFrame(form, text="Interpolation onto Measurement grid (Step 9)",
                               font=("Arial", 10, "bold"))
        interp.pack(fill=tk.X, padx=4, pady=(0, 6))
        ir = tk.Frame(interp)
        ir.pack(fill=tk.X, padx=6, pady=4)
        tk.Label(ir, text="Method:").pack(side=tk.LEFT)
        from utils.regrid import SUPPORTED_METHODS
        self.interp_method_var = tk.StringVar(
            value=self.mesh.interp_method if self.mesh.interp_method in SUPPORTED_METHODS
            else "linear"
        )
        tk.OptionMenu(ir, self.interp_method_var, *SUPPORTED_METHODS).pack(
            side=tk.LEFT, padx=4,
        )
        tk.Label(
            ir,
            text="linear (default) — fast, preserves A≥0. nearest — no smoothing. cubic — smoothest.",
            fg="#555", anchor=tk.W,
        ).pack(side=tk.LEFT, padx=8, fill=tk.X, expand=True)

        # ---- Validation status ----
        status_frame = tk.LabelFrame(form, text="Validation", font=("Arial", 10, "bold"))
        status_frame.pack(fill=tk.X, padx=4, pady=(0, 6))
        self.status_label = tk.Label(status_frame, text="Not validated yet.",
                                     justify=tk.LEFT, anchor=tk.W, fg="#555")
        self.status_label.pack(fill=tk.X, padx=6, pady=4)

        # ---- Buttons ----
        btn_frame = tk.Frame(form)
        btn_frame.pack(fill=tk.X, pady=8)
        tk.Button(btn_frame, text="Validate", command=self._on_validate,
                  bg="#FF9800", fg="white", width=10).pack(side=tk.LEFT, padx=4)
        tk.Button(btn_frame, text="Help", command=self._show_help, width=8).pack(side=tk.LEFT, padx=4)
        self.ok_btn = tk.Button(btn_frame, text="OK", command=self._on_ok,
                                bg="#4CAF50", fg="white", width=10, state="disabled")
        self.ok_btn.pack(side=tk.LEFT, padx=4)
        tk.Button(btn_frame, text="Cancel", command=self.destroy, width=10).pack(side=tk.LEFT, padx=4)

        self.grab_set()
        # If we already have a validated mesh from a previous bind, prime
        # the validation status (don't re-load unless user clicks Validate).
        if self.mesh.is_bound:
            self.status_label.configure(
                text=(f"Previously validated: Nx={self.mesh.cached_nx}, "
                      f"Ny={self.mesh.cached_ny}, NEb={self.mesh.cached_neb} "
                      f"({self.mesh.cached_total_points} points)\n"
                      f"Click Validate to re-check after changing files."),
                fg="#1B5E20")
            # Allow OK without re-validation only when nothing has changed.
            self._validated = True
            self.ok_btn.configure(state="normal")

        # CRITICAL: ``wait_window`` blocks the caller until the dialog
        # is destroyed (by OK, Cancel, or the window manager).  Without
        # it, the caller's ``if dlg.result is not None:`` check runs
        # *before* the user has had a chance to press OK — and would
        # always see ``result = None`` (the constructor default).  This
        # was the root cause of the 2026-06-13 "bind A shows NOT BOUND
        # after OK" bug for both mesh and spectral bindings.  See the
        # matching fix in ``BindSpectralDialog.__init__``.
        self.wait_window()

    # ------------------------------------------------------------------
    # Row construction
    # ------------------------------------------------------------------
    def _add_file_row(self, parent, label, initial_path, initial_fmt, key):
        """Add a labeled row with a file entry, a Browse button, and
        a format selector. Returns the (path_var, fmt_var) tuple.
        """
        row = tk.Frame(parent)
        row.pack(fill=tk.X, padx=4, pady=2)
        tk.Label(row, text=label, width=22, anchor=tk.W).pack(side=tk.LEFT)

        path_var = tk.StringVar(value=initial_path or "")
        tk.Entry(row, textvariable=path_var, width=42).pack(side=tk.LEFT, padx=2, fill=tk.X, expand=True)

        def browse():
            ftypes = [("NumPy .npy", "*.npy"), ("NumPy .npz", "*.npz"),
                      ("Text", "*.txt"), ("CSV", "*.csv"), ("All", "*.*")]
            path = tk.filedialog.askopenfilename(filetypes=ftypes)
            if path:
                path_var.set(path)
        tk.Button(row, text="Browse", command=browse, width=8).pack(side=tk.LEFT, padx=2)

        # Format selector: infer from extension by default.
        inferred = initial_fmt or self._infer_format(path_var.get())
        fmt_var = tk.StringVar(value=inferred)
        formats = list(SUPPORTED_FORMATS) if key != "basis" else ["txt"]
        om = tk.OptionMenu(row, fmt_var, *formats)
        om.configure(width=5)
        om.pack(side=tk.LEFT, padx=2)
        # If user changes the file path, update the inferred format.
        path_var.trace_add("write", lambda *_: fmt_var.set(self._infer_format(path_var.get())))
        return path_var, fmt_var

    @staticmethod
    def _infer_format(path: str) -> str:
        if not path:
            return "npy"
        p = path.lower()
        if p.endswith(".npz"):
            return "npz"
        if p.endswith(".csv"):
            return "csv"
        if p.endswith(".txt") or p.endswith(".dat"):
            return "txt"
        return "npy"

    # ------------------------------------------------------------------
    # Validate
    # ------------------------------------------------------------------
    def _collect(self):
        """Pull current UI state into a candidate BoundExternalMesh."""
        from shared.models import BoundExternalMesh
        m = BoundExternalMesh()
        m.kx_mesh_file = self.kx_var[0].get() or None
        m.kx_mesh_format = self.kx_var[1].get()
        m.ky_mesh_file = self.ky_var[0].get() or None
        m.ky_mesh_format = self.ky_var[1].get()
        m.eb_mesh_file = self.eb_var[0].get() or None
        m.eb_mesh_format = self.eb_var[1].get()
        m.intensity_mesh_file = self.it_var[0].get() or None
        m.intensity_mesh_format = self.it_var[1].get()
        m.orbital_vec_mesh_file = self.ov_var[0].get() or None
        m.orbital_vec_mesh_format = self.ov_var[1].get()
        m.orbital_vec_basis_file = self.ob_var[0].get() or None
        m.interp_method = self.interp_method_var.get()
        return m

    def _on_validate(self):
        candidate = self._collect()
        # Don't keep arrays around — we just want the shape verdict.
        res = validate_bound_mesh(candidate, keep_arrays=False)
        if res.is_valid:
            self._validated = True
            self.ok_btn.configure(state="normal")
            msg = (f"OK — Nx={res.nx}, Ny={res.ny}, NEb={res.neb}  "
                   f"({res.total_points} points)\n"
                   f"Intensity shape: {res.intensity_shape}")
            if res.orbital_vec_shape:
                msg += f"\nOrbital-vec shape: {res.orbital_vec_shape}  (n_orbital={res.n_orbital})"
            if res.basis_labels:
                msg += f"\nBasis: {', '.join(res.basis_labels)}"
            self.status_label.configure(text=msg, fg="#1B5E20")
        else:
            self._validated = False
            self.ok_btn.configure(state="disabled")
            self.status_label.configure(
                text=f"Validation failed:\n  {res.error_message}", fg="#B71C1C")

    def _on_ok(self):
        if not self._validated:
            messagebox.showwarning("Not validated",
                                   "Click Validate first; the mesh must pass shape check.")
            return
        candidate = self._collect()
        # Re-run validation with arrays so we can stash the cached shape.
        res = validate_bound_mesh(candidate, keep_arrays=False)
        if not res.is_valid:
            messagebox.showerror("Validation failed",
                                 f"Mesh no longer validates:\n{res.error_message}")
            return
        commit_validation(candidate, res)
        self.result = candidate
        self.destroy()

    def _show_help(self):
        text = (
            "Bind External Mesh — file shapes:\n\n"
            "  Kx / Ky / Eb: 1D arrays of length Nx, Ny, NEb\n"
            "  Intensity:    3D array of shape (Nx, Ny, NEb)  OR\n"
            "                1D flattened of length Nx*Ny*NEb\n\n"
            "Optional:\n"
            "  Orbital-vec:  4D (Nx, Ny, NEb, O)  — per-(k,Eb) per orbital\n"
            "                3D (Nx, Ny, O)       — Eb-independent\n"
            "                2D (N_total, O)      — flattened\n"
            "                1D (O,)              — constant across all points\n"
            "  Basis labels: text file, one label per line, count == O\n\n"
            "Formats per file: npy / npz / txt / csv.\n"
            "The Validate button checks every shape and locks in Nx/Ny/NEb."
        )
        messagebox.showinfo("Bind Mesh Help", text)


class BindSpectralDialog(tk.Toplevel):
    """Dialog for binding an external A(k, Eb) file to a measurement.

    Behaviour mirrors :class:`BindMeshDialog`:
      - User picks the A file path + format (npy / npz).
      - "Validate" runs the shape / physics check in
        :mod:`clotho_gui.utils.spectral_loader` and shows the result
        + shape + range in a status label.
      - "OK" is only enabled once validation has succeeded.  On OK
        the dialog sets ``self.result`` to a populated
        :class:`BoundExternalSpectral` (the caller writes it back onto
        the measurement).
      - "Cancel" closes the dialog with ``self.result = None``.
    """

    def __init__(self, parent, title, initial_spectral=None):
        super().__init__(parent)
        self.title(title)
        self.result = None

        # Working copy so we can mutate freely without touching the
        # caller's binding until OK is pressed.
        from shared.models import BoundExternalSpectral
        self.binding = BoundExternalSpectral.from_dict(
            initial_spectral.to_dict() if initial_spectral else {}
        )
        self._validated = False

        # ----- Layout -----
        self.geometry("640x380")
        outer = tk.Frame(self)
        outer.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

        # ---- Required A file ----
        req = tk.LabelFrame(outer, text="Required A(k, Eb) file",
                            font=("Arial", 10, "bold"))
        req.pack(fill=tk.X, padx=4, pady=(4, 6))

        row = tk.Frame(req)
        row.pack(fill=tk.X, padx=4, pady=4)
        tk.Label(row, text="A file:", width=12, anchor=tk.W).pack(side=tk.LEFT)
        self.a_path_var = tk.StringVar(value=self.binding.a_mesh_file or "")
        path_entry = tk.Entry(row, textvariable=self.a_path_var, width=50)
        path_entry.pack(side=tk.LEFT, padx=4)
        tk.Button(row, text="Browse...", command=self._browse_a).pack(side=tk.LEFT, padx=4)

        row2 = tk.Frame(req)
        row2.pack(fill=tk.X, padx=4, pady=4)
        tk.Label(row2, text="Format:", width=12, anchor=tk.W).pack(side=tk.LEFT)
        self.a_fmt_var = tk.StringVar(value=self.binding.a_mesh_format or "npz")
        ttk.Combobox(
            row2, textvariable=self.a_fmt_var,
            values=("npz", "npy"), state="readonly", width=10,
        ).pack(side=tk.LEFT, padx=4)

        # ---- Optional metadata sidecar ----
        opt = tk.LabelFrame(outer, text="Optional metadata sidecar (JSON)",
                            font=("Arial", 10, "bold"))
        opt.pack(fill=tk.X, padx=4, pady=(0, 6))
        row3 = tk.Frame(opt)
        row3.pack(fill=tk.X, padx=4, pady=4)
        tk.Label(row3, text="Metadata:", width=12, anchor=tk.W).pack(side=tk.LEFT)
        self.meta_path_var = tk.StringVar(value=self.binding.a_metadata_file or "")
        tk.Entry(row3, textvariable=self.meta_path_var, width=50).pack(side=tk.LEFT, padx=4)
        tk.Button(row3, text="Browse...", command=self._browse_meta).pack(side=tk.LEFT, padx=4)

        # ---- Interpolation method (Step 9) ----
        interp_frame = tk.LabelFrame(
            outer, text="Interpolation onto Measurement grid (Step 9)",
            font=("Arial", 10, "bold"),
        )
        interp_frame.pack(fill=tk.X, padx=4, pady=(0, 6))
        row4 = tk.Frame(interp_frame)
        row4.pack(fill=tk.X, padx=4, pady=4)
        tk.Label(row4, text="Method:", width=12, anchor=tk.W).pack(side=tk.LEFT)
        from utils.regrid import SUPPORTED_METHODS
        self.interp_method_var = tk.StringVar(
            value=self.binding.interp_method
            if self.binding.interp_method in SUPPORTED_METHODS
            else "linear"
        )
        ttk.Combobox(
            row4, textvariable=self.interp_method_var,
            values=SUPPORTED_METHODS, state="readonly", width=10,
        ).pack(side=tk.LEFT, padx=4)
        tk.Label(
            row4,
            text="linear (default) — fast, preserves A≥0. nearest — no smoothing. cubic — smoothest.",
            fg="#555", anchor=tk.W,
        ).pack(side=tk.LEFT, padx=8, fill=tk.X, expand=True)

        # ---- Status / cached info ----
        self._status_var = tk.StringVar(
            value="Click 'Validate' to check the file (must be 3-D, finite, non-negative)."
        )
        status = tk.Label(
            outer, textvariable=self._status_var,
            font=("Arial", 9), fg="#444", justify=tk.LEFT, anchor=tk.W,
            wraplength=600,
        )
        status.pack(fill=tk.X, padx=4, pady=4)

        # ---- Buttons ----
        btn_row = tk.Frame(outer)
        btn_row.pack(fill=tk.X, padx=4, pady=8)

        tk.Button(btn_row, text="Validate", command=self._validate,
                  bg="#00BCD4", fg="white", width=10).pack(side=tk.LEFT, padx=2)
        tk.Button(btn_row, text="Help", command=self._help,
                  width=8).pack(side=tk.LEFT, padx=2)
        self.ok_btn = tk.Button(btn_row, text="OK", command=self._on_ok,
                                bg="#4CAF50", fg="white", width=10, state=tk.DISABLED)
        self.ok_btn.pack(side=tk.RIGHT, padx=2)
        tk.Button(btn_row, text="Cancel", command=self._on_cancel,
                  width=10).pack(side=tk.RIGHT, padx=2)

        # Make modal
        self.transient(parent)
        self.grab_set()
        self.focus_set()
        # CRITICAL: ``wait_window`` blocks the caller until the dialog
        # is destroyed.  Without it, the caller's
        # ``if dlg.result is not None:`` check would run *before* the
        # user has had a chance to press OK — and would always see
        # ``result = None`` (the constructor default).  This was the
        # root cause of the 2026-06-13 "bind A shows NOT BOUND after
        # OK" bug: the bind silently fell through because the caller
        # never waited for the user's OK click.
        self.wait_window()

    # ------------------------------------------------------------------
    # File pickers
    # ------------------------------------------------------------------
    def _browse_a(self) -> None:
        path = filedialog.askopenfilename(
            title="Select A(k, Eb) file",
            filetypes=[("NumPy archive", "*.npz"), ("NumPy array", "*.npy"),
                       ("All files", "*.*")],
        )
        if path:
            self.a_path_var.set(path)
            # Auto-set format by extension
            if path.lower().endswith(".npy"):
                self.a_fmt_var.set("npy")
            else:
                self.a_fmt_var.set("npz")
            self._invalidate()

    def _browse_meta(self) -> None:
        path = filedialog.askopenfilename(
            title="Select metadata JSON",
            filetypes=[("JSON", "*.json"), ("All files", "*.*")],
        )
        if path:
            self.meta_path_var.set(path)
            self._invalidate()

    # ------------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------------
    def _invalidate(self) -> None:
        """Clear the validation cache whenever the user edits inputs."""
        self._validated = False
        self.ok_btn.configure(state=tk.DISABLED)
        self._status_var.set("Edited — re-validate before OK is enabled.")

    def _validate(self) -> None:
        from clotho_gui.utils.spectral_loader import (
            validate_bound_spectral, commit_validation,
        )
        # Update the working binding with the current form values
        self.binding.a_mesh_file = self.a_path_var.get().strip() or None
        self.binding.a_mesh_format = self.a_fmt_var.get()
        self.binding.a_metadata_file = self.meta_path_var.get().strip() or None
        self.binding.interp_method = self.interp_method_var.get()
        res = validate_bound_spectral(self.binding, keep_arrays=False)
        if not res.is_valid:
            self._validated = False
            self.ok_btn.configure(state=tk.DISABLED)
            self._status_var.set(f"FAILED: {res.error_message}")
            return
        commit_validation(self.binding, res)
        self._validated = True
        self.ok_btn.configure(state=tk.NORMAL)
        bits = [
            f"OK — shape {res.a_shape}",
            f"A in [{res.a_min:.3g}, {res.a_max:.3g}]",
        ]
        if res.metadata_form:
            bits.append(f"Σ={res.metadata_form}")
        if res.metadata_summary:
            bits.append(res.metadata_summary)
        self._status_var.set("  •  ".join(bits))

    # ------------------------------------------------------------------
    # OK / Cancel
    # ------------------------------------------------------------------
    def _on_ok(self) -> None:
        """User pressed OK.  Commit the working binding to ``self.result``
        and close the dialog.

        Behaviour:
          * If validation succeeded (``self._validated`` is True), the
            working binding is returned (and any pending form edits are
            re-applied first so we don't lose a quick path tweak).
          * If validation never ran, we still fall back to the form
            values so the user can still bind a file they typed in
            manually.  ``validate_bound_spectral`` is run one more
            time as a final guard; on failure we return the freshly
            filled binding (caller can decide what to do).
          * ``self.destroy()`` is **always** called so the dialog
            cannot be left open on screen.
        """
        # Re-commit the latest form values first so a fast post-Validate
        # edit is not silently dropped.
        self.binding.a_mesh_file = self.a_path_var.get().strip() or None
        self.binding.a_mesh_format = self.a_fmt_var.get()
        self.binding.a_metadata_file = self.meta_path_var.get().strip() or None
        self.binding.interp_method = self.interp_method_var.get()

        if not self._validated:
            # Validate once more so the caller receives a binding
            # whose ``is_bound`` flag matches the form.  This catches
            # the rare case where OK is pressed without a prior
            # Validate (e.g. double-click fast users on some Tk
            # builds where the OK button can be clicked while the
            # focus is still in the path entry).
            try:
                from clotho_gui.utils.spectral_loader import (
                    validate_bound_spectral, commit_validation,
                )
                res = validate_bound_spectral(self.binding, keep_arrays=False)
                if res.is_valid:
                    commit_validation(self.binding, res)
                    self._validated = True
            except Exception:
                pass

        # CRITICAL: assign result BEFORE destroy so the caller can
        # always read it back, even if the dialog gets torn down
        # mid-callback.
        self.result = self.binding

        try:
            self._log_bind_event(
                "ok_clicked",
                validated=self._validated,
                is_bound=self.binding.is_bound,
                a_mesh_file=self.binding.a_mesh_file,
            )
        except Exception:
            pass

        # Always destroy — even if logging raised above — so the
        # user never sees a stuck dialog.
        try:
            self.destroy()
        except tk.TclError:
            pass

    def _log_bind_event(self, tag: str, **kwargs) -> None:
        """Best-effort debug log to ``clotho_gui/data/bind_a_debug.log``.

        Used to diagnose ``_bind_spectral`` "still NOT BOUND" reports
        like the one captured on 2026-06-13: each phase of the
        dialog flow appends one line, so we can read the trail
        back from the file and see exactly which step succeeded.
        """
        try:
            from shared.paths import DATA_DIR
            os.makedirs(DATA_DIR, exist_ok=True)
            log_path = os.path.join(DATA_DIR, "bind_a_debug.log")
            with open(log_path, "a", encoding="utf-8") as f:
                f.write(f"{tag}: {kwargs!r}\n")
        except Exception:
            pass

    def _on_cancel(self) -> None:
        self.result = None
        self.destroy()

    def _help(self) -> None:
        text = (
            "A(k, Eb) is a 3-D spectral-function array (Nx, Ny, NEb).\n\n"
            "Required:\n"
            "  A file (.npz with 'A' key, or .npy):\n"
            "    shape (Nx, Ny, NEb)\n"
            "    finite everywhere\n"
            "    non-negative (spectral function property)\n\n"
            "Optional:\n"
            "  metadata JSON sidecar — typically written by the TB\n"
            "  pipeline (crystal + Σ form + parameters). Loaded but\n"
            "  not shape-checked.\n\n"
            "After binding, open the Simulation module and select\n"
            "'A source: bound_spectral' in the Step-2 panel — the\n"
            "Compute I button will use this A as the input to\n"
            "I = A^2 * |M|^2 (after a grid-compatibility check\n"
            "against the cached M).\n"
        )
        messagebox.showinfo("Bind A(k, Eb) Help", text)

# ============================================================================
# 28/32  clotho_gui/module_guis/external_file_generator.py
# ============================================================================

"""
External File Generator Module for Clotho GUI.

Provides tools to:
1. Import 2D band data and extract (Kx, Ky, E) points via drawing
2. Edit orbital basis ordering with indexed blocks
3. Generate constant orbital vector files
"""
import sys
import os
from typing import List, Tuple, Optional

from module_guis.base_module import BaseModuleGUI
from shared.models import (
    Measurement, MappingParameters, LightParameters, ExternalDataParameters,
)
from utils.json_handler import JSONHandler
from shared.events import EventType

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import numpy as np
import matplotlib
matplotlib.use('Agg')
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
import customtkinter as ctk


class ExternalFileGeneratorModule(BaseModuleGUI):
    """Module for generating external data files for user_defined_range measurements."""

    def __init__(self, parent, main_gui):
        super().__init__(parent, main_gui)
        self.parent.title("External File Generator")
        self.parent.geometry("1200x800")

        # Data state
        self.current_data = None  # 2D scalar data array (intensity)
        self.kx_grid = None  # Kx meshgrid
        self.ky_grid = None  # Ky meshgrid
        self.eb_data = None  # binding energy meshgrid
        self.extracted_points = []  # list of (Kx, Ky, Eb, Intensity)
        self.has_intensity = False  # whether current_data is present

        # Per-point orbital values: list of n_orbitals-length lists, one per extracted point
        self.per_point_orbital: List[List[float]] = []

        # Undo / batch tracking: list of (tag, [(Kx,Ky,Eb,I), ...])
        self.last_draw_batch = []

        # Interpolator cache for hover (avoids rebuilding on every mouse move)
        self._cached_intensity_interp = None
        self._cached_intensity_key = None
        self._cached_eb_interp = None
        self._cached_eb_key = None

        # Orbital basis state
        self.basis_indices = list(range(1, 10))
        self.basis_names = ['4s', '4py', '4pz', '4px', '4dxy', '4dyz', '4dz2', '4dxz', '4dx2-y2']
        self.selected_basis_idx = None

        # Orbital values state
        self.orbital_values = [0.0] * 9
        # C-section default values mirror (synced on every _rebuild_value_entries)
        self.default_orbital_values: List[float] = [0.0] * 9

        # Drawing state
        self.drawing_mode = None  # 'line', 'ellipse', 'point'
        self.line_points = []  # for line drawing: [(x1,y1), (x2,y2)]
        self.ellipse_points = []  # for ellipse: [center, major, minor]
        self.line_preview_pts = []  # points to preview along the line
        self.ellipse_preview_pts = []  # points to preview along the ellipse
        self.n_line_points = tk.IntVar(value=50)
        self.n_ellipse_points = tk.IntVar(value=100)

        # 2-click ellipse mode
        self.ellipse_mode = tk.StringVar(value="3click")  # "3click" or "2click"
        self.ellipse_2click_anchor: Optional[Tuple[float, float]] = None

        # Treeview (lazily set in create_widgets)
        self.treeview_points = None  # ttk.Treeview
        self._highlighted_point_idx: Optional[int] = None

        self.create_widgets()
        self.on_open()

    def create_widgets(self):
        """Create all module widgets."""
        # Configure grid: PanedWindow fills the whole parent
        self.parent.rowconfigure(0, weight=1)
        self.parent.columnconfigure(0, weight=1)

        # Horizontal PanedWindow provides a draggable sash between left/right panels
        paned = ttk.PanedWindow(self.parent, orient=tk.HORIZONTAL)
        paned.grid(row=0, column=0, sticky='nsew')

        # Left panel - dual-scrollbar container (vertical + horizontal)
        left_outer, left_frame = self._build_dual_scroll_container(
            paned, min_width=400
        )

        # Right panel - Plot area
        right_frame = ctk.CTkFrame(paned)
        right_frame.rowconfigure(0, weight=1)
        right_frame.columnconfigure(0, weight=1)

        # Add both panes to the PanedWindow
        paned.add(left_outer)
        paned.add(right_frame)

        # The min width of the left scrollable column is enforced by the inner
        # grid_columnconfigure(minsize=...) in _build_dual_scroll_container, so
        # the sash can't drag the left pane below that floor.

        # Set initial sash position to ~30% of parent width after first draw
        def _init_sash(_event=None):
            try:
                total = paned.winfo_width()
                if total > 200:
                    # 30% left, 70% right by default
                    paned.sashpos(0, int(total * 0.30))
            except Exception:
                pass
        paned.bind('<Map>', _init_sash)

        # === LEFT PANEL ===

        # --- Section A: 2D Band Data Import ---
        section_a = ctk.CTkFrame(left_frame)
        section_a.pack(fill=tk.X, padx=5, pady=5)
        ctk.CTkLabel(section_a, text="A. 2D Band Data Import", font=("Arial", 12, "bold")).pack(anchor=tk.W, padx=5, pady=5)

        # Load mesh controls
        mesh_frame = ctk.CTkFrame(section_a)
        mesh_frame.pack(fill=tk.X, padx=5, pady=2)
        ctk.CTkButton(mesh_frame, text="Load Kx Mesh", command=self._load_kx_mesh, width=90).pack(side=tk.LEFT, padx=2)
        ctk.CTkButton(mesh_frame, text="Load Ky Mesh", command=self._load_ky_mesh, width=90).pack(side=tk.LEFT, padx=2)
        ctk.CTkButton(mesh_frame, text="Load Eb Mesh", command=self._load_eb_mesh, width=90).pack(side=tk.LEFT, padx=2)

        # Mesh status
        mesh_status_frame = ctk.CTkFrame(section_a)
        mesh_status_frame.pack(fill=tk.X, padx=5, pady=2)
        self.kx_status_label = ctk.CTkLabel(mesh_status_frame, text="Kx: --", width=80)
        self.kx_status_label.pack(side=tk.LEFT)
        self.ky_status_label = ctk.CTkLabel(mesh_status_frame, text="Ky: --", width=80)
        self.ky_status_label.pack(side=tk.LEFT)
        self.eb_status_label = ctk.CTkLabel(mesh_status_frame, text="Eb: --", width=80)
        self.eb_status_label.pack(side=tk.LEFT)

        # Load intensity data
        intensity_frame = ctk.CTkFrame(section_a)
        intensity_frame.pack(fill=tk.X, padx=5, pady=2)
        ctk.CTkButton(intensity_frame, text="Load Intensity", command=self._load_intensity_data, width=90).pack(side=tk.LEFT, padx=2)
        self.data_format_var = ctk.StringVar(value="txt")
        ctk.CTkOptionMenu(intensity_frame, variable=self.data_format_var, values=["txt", "csv", "npy"], width=60).pack(side=tk.LEFT, padx=2)
        self.data_shape_label = ctk.CTkLabel(intensity_frame, text="Shape: --")
        self.data_shape_label.pack(side=tk.LEFT, padx=5)

        # Intensity data axis mapping
        axis_frame = ctk.CTkFrame(section_a)
        axis_frame.pack(fill=tk.X, padx=5, pady=2)
        ctk.CTkLabel(axis_frame, text="Data X-axis:").pack(side=tk.LEFT, padx=2)
        self.intensity_x_var = ctk.StringVar(value="Kx")
        x_axis_menu = ctk.CTkOptionMenu(axis_frame, variable=self.intensity_x_var,
                                        values=["Kx", "Ky", "Eb"], width=70,
                                        command=lambda _v: self._on_axis_change())
        x_axis_menu.pack(side=tk.LEFT, padx=2)
        ctk.CTkLabel(axis_frame, text="Data Y-axis:").pack(side=tk.LEFT, padx=2)
        self.intensity_y_var = ctk.StringVar(value="Ky")
        y_axis_menu = ctk.CTkOptionMenu(axis_frame, variable=self.intensity_y_var,
                                        values=["Kx", "Ky", "Eb"], width=70,
                                        command=lambda _v: self._on_axis_change())
        y_axis_menu.pack(side=tk.LEFT, padx=2)

        # --- Drawing Tools ---
        drawing_frame = ctk.CTkFrame(section_a)
        drawing_frame.pack(fill=tk.X, padx=5, pady=5)
        ctk.CTkLabel(drawing_frame, text="Drawing Tools:").pack(anchor=tk.W)

        # Number of points setting
        npts_frame = ctk.CTkFrame(drawing_frame)
        npts_frame.pack(fill=tk.X, pady=2)
        ctk.CTkLabel(npts_frame, text="Line pts:").pack(side=tk.LEFT, padx=2)
        npts_entry = ctk.CTkEntry(npts_frame, textvariable=self.n_line_points, width=50, justify='center')
        npts_entry.pack(side=tk.LEFT, padx=2)
        ctk.CTkLabel(npts_frame, text="Ellipse pts:").pack(side=tk.LEFT, padx=2)
        npts_entry2 = ctk.CTkEntry(npts_frame, textvariable=self.n_ellipse_points, width=50, justify='center')
        npts_entry2.pack(side=tk.LEFT, padx=2)

        tool_btn_frame = ctk.CTkFrame(drawing_frame)
        tool_btn_frame.pack(fill=tk.X)
        self.line_btn = ctk.CTkButton(tool_btn_frame, text="Line", width=60, command=lambda: self._set_drawing_mode('line'))
        self.line_btn.pack(side=tk.LEFT, padx=2)
        self.ellipse_btn = ctk.CTkButton(tool_btn_frame, text="Ellipse", width=60, command=lambda: self._set_drawing_mode('ellipse'))
        self.ellipse_btn.pack(side=tk.LEFT, padx=2)
        self.point_btn = ctk.CTkButton(tool_btn_frame, text="Point", width=60, command=lambda: self._set_drawing_mode('point'))
        self.point_btn.pack(side=tk.LEFT, padx=2)
        ctk.CTkButton(tool_btn_frame, text="Clear", width=60, command=self._clear_drawing).pack(side=tk.LEFT, padx=2)

        # Undo / Delete Last row
        edit_btn_frame = ctk.CTkFrame(drawing_frame)
        edit_btn_frame.pack(fill=tk.X, pady=2)
        ctk.CTkButton(edit_btn_frame, text="Undo", width=80, command=self._undo_last_draw).pack(side=tk.LEFT, padx=2)
        ctk.CTkButton(edit_btn_frame, text="Delete Last", width=80, command=self._delete_last_point).pack(side=tk.LEFT, padx=2)

        self.drawing_mode_label = ctk.CTkLabel(drawing_frame, text="Mode: None", text_color="gray")
        self.drawing_mode_label.pack(anchor=tk.W, pady=2)

        # Ellipse interaction mode (3-click legacy vs 2-click drag)
        ellipse_mode_frame = ctk.CTkFrame(drawing_frame)
        ellipse_mode_frame.pack(fill=tk.X, pady=2)
        ctk.CTkLabel(ellipse_mode_frame, text="Ellipse mode:").pack(side=tk.LEFT, padx=2)
        ctk.CTkRadioButton(ellipse_mode_frame, text="3-click", variable=self.ellipse_mode,
                           value="3click", width=18).pack(side=tk.LEFT, padx=2)
        ctk.CTkRadioButton(ellipse_mode_frame, text="2-click drag", variable=self.ellipse_mode,
                           value="2click", width=18).pack(side=tk.LEFT, padx=2)

        # Extracted points info
        extract_frame = ctk.CTkFrame(section_a)
        extract_frame.pack(fill=tk.X, padx=5, pady=5)
        self.extracted_count_label = ctk.CTkLabel(extract_frame, text="Extracted Points: 0")
        self.extracted_count_label.pack(anchor=tk.W)
        self.extracted_info_label = ctk.CTkLabel(extract_frame, text="Last: --", text_color="gray", font=("Arial", 9))
        self.extracted_info_label.pack(anchor=tk.W)

        # Export buttons
        export_btn_frame = ctk.CTkFrame(section_a)
        export_btn_frame.pack(fill=tk.X, padx=5, pady=5)
        ctk.CTkButton(export_btn_frame, text="Export KxKyEb", command=self._export_kxkyeb).pack(side=tk.LEFT, padx=2)
        ctk.CTkButton(export_btn_frame, text="Export KxKyEbIntensity", command=self._export_kxkyeb_intensity).pack(side=tk.LEFT, padx=2)
        ctk.CTkButton(export_btn_frame, text="Export Intensity", command=self._export_intensity).pack(side=tk.LEFT, padx=2)

        # --- Bundle / Workflow row ---
        bundle_frame = ctk.CTkFrame(section_a)
        bundle_frame.pack(fill=tk.X, padx=5, pady=5)
        ctk.CTkLabel(bundle_frame, text="Workflow:", font=("Arial", 10, "bold")).pack(side=tk.LEFT, padx=2)
        ctk.CTkButton(bundle_frame, text="Load KxKyEb File...", width=120, command=self._load_kxkyeb_combined).pack(side=tk.LEFT, padx=2)
        ctk.CTkButton(bundle_frame, text="Load Matched Set...", width=120, command=self._load_matched_set).pack(side=tk.LEFT, padx=2)
        ctk.CTkButton(bundle_frame, text="Export Bundle...", width=120, command=self._export_bundle).pack(side=tk.LEFT, padx=2)
        ctk.CTkButton(bundle_frame, text="Send to Measurement", width=120, command=self._send_to_measurement).pack(side=tk.LEFT, padx=2)

        # Hover coordinate label
        self.hover_label = ctk.CTkLabel(section_a, text="Cursor: Kx=-- Ky=--  Eb=--  I=--",
                                       text_color="gray", font=("Arial", 9))
        self.hover_label.pack(anchor=tk.W, padx=5, pady=2)

        # --- Per-point orbital table (Section A) ---
        ctk.CTkLabel(section_a, text="Extracted Points & Per-Point Orbital:",
                     font=("Arial", 10, "bold")).pack(anchor=tk.W, padx=5, pady=(8, 2))

        # Treeview with horizontal + vertical scrollbars
        tree_container = ctk.CTkFrame(section_a)
        tree_container.pack(fill=tk.X, padx=5, pady=2)
        self.treeview_points = ttk.Treeview(
            tree_container, show='headings', height=8,
            columns=('#', 'Kx', 'Ky', 'Eb', 'I') + tuple(self.basis_names),
        )
        self.treeview_points.heading('#', text='#')
        self.treeview_points.heading('Kx', text='Kx')
        self.treeview_points.heading('Ky', text='Ky')
        self.treeview_points.heading('Eb', text='Eb')
        self.treeview_points.heading('I', text='I')
        for b in self.basis_names:
            self.treeview_points.heading(b, text=b)
        self.treeview_points.column('#', width=30, anchor='e')
        self.treeview_points.column('Kx', width=70, anchor='e')
        self.treeview_points.column('Ky', width=70, anchor='e')
        self.treeview_points.column('Eb', width=70, anchor='e')
        self.treeview_points.column('I', width=70, anchor='e')
        for b in self.basis_names:
            self.treeview_points.column(b, width=55, anchor='e')
        vsb = ttk.Scrollbar(tree_container, orient='vertical', command=self.treeview_points.yview)
        hsb = ttk.Scrollbar(tree_container, orient='horizontal', command=self.treeview_points.xview)
        self.treeview_points.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        self.treeview_points.grid(row=0, column=0, sticky='nsew')
        vsb.grid(row=0, column=1, sticky='ns')
        hsb.grid(row=1, column=0, sticky='ew')
        tree_container.rowconfigure(0, weight=1)
        tree_container.columnconfigure(0, weight=1)
        # Editable cells: double-click enters edit mode via Entry overlay
        self.treeview_points.bind('<Double-1>', self._on_treeview_double_click)
        self.treeview_points.bind('<<TreeviewSelect>>', self._on_treeview_select)
        # Right-click context menu (delete row)
        self._treeview_context_menu = tk.Menu(self.parent, tearoff=0)
        self._treeview_context_menu.add_command(label="Delete this point",
                                               command=self._treeview_delete_selected)
        self.treeview_points.bind('<Button-3>', self._on_treeview_right_click)
        # (matplotlib pick_event is connected after self.canvas is created below)

        # Per-point orbital toolbar
        perpt_btn_frame = ctk.CTkFrame(section_a)
        perpt_btn_frame.pack(fill=tk.X, padx=5, pady=2)
        ctk.CTkButton(perpt_btn_frame, text="Import Orbital CSV", width=120,
                      command=self._import_orbital_csv).pack(side=tk.LEFT, padx=2)
        ctk.CTkButton(perpt_btn_frame, text="Normalize per row", width=120,
                      command=self._normalize_per_row).pack(side=tk.LEFT, padx=2)
        ctk.CTkButton(perpt_btn_frame, text="Reset to Uniform", width=120,
                      command=self._reset_orbital_uniform).pack(side=tk.LEFT, padx=2)
        ctk.CTkButton(perpt_btn_frame, text="Clear Orbital", width=100,
                      command=self._clear_orbital).pack(side=tk.LEFT, padx=2)

        # --- Section B: Orbital Basis Editor ---
        section_b = ctk.CTkFrame(left_frame)
        section_b.pack(fill=tk.X, padx=5, pady=10)
        ctk.CTkLabel(section_b, text="B. Orbital Basis Editor", font=("Arial", 12, "bold")).pack(anchor=tk.W, padx=5, pady=5)

        # Basis name blocks
        self.basis_btn_frame = ctk.CTkFrame(section_b)
        self.basis_btn_frame.pack(fill=tk.X, padx=5, pady=5)
        self.basis_buttons = []
        self._create_basis_buttons()

        # Basis controls
        basis_ctrl_frame = ctk.CTkFrame(section_b)
        basis_ctrl_frame.pack(fill=tk.X, padx=5, pady=5)
        ctk.CTkButton(basis_ctrl_frame, text="Delete Selected", command=self._delete_selected_basis, width=100).pack(side=tk.LEFT, padx=2)
        ctk.CTkButton(basis_ctrl_frame, text="Add Block", command=self._add_basis_block, width=100).pack(side=tk.LEFT, padx=2)
        ctk.CTkButton(basis_ctrl_frame, text="Load Basis", command=self._load_basis_file, width=100).pack(side=tk.LEFT, padx=2)
        ctk.CTkButton(basis_ctrl_frame, text="Save Basis", command=self._save_basis_file, width=100).pack(side=tk.LEFT, padx=2)

        # Preview
        self.basis_preview_label = ctk.CTkLabel(section_b, text="Preview: ", wraplength=300, justify=tk.LEFT)
        self.basis_preview_label.pack(anchor=tk.W, padx=5)
        self._update_basis_preview()

        # --- Section C: Default Orbital Values ---
        section_c = ctk.CTkFrame(left_frame)
        section_c.pack(fill=tk.X, padx=5, pady=10)
        ctk.CTkLabel(section_c, text="C. Default Orbital Values (for new points)",
                     font=("Arial", 12, "bold")).pack(anchor=tk.W, padx=5, pady=5)

        # Value entries
        self.values_frame = ctk.CTkFrame(section_c)
        self.values_frame.pack(fill=tk.X, padx=5, pady=2)
        ctk.CTkLabel(self.values_frame, text="Defaults:").pack(side=tk.LEFT, padx=2)
        self.value_entries = []
        self._rebuild_value_entries()

        # Normalize buttons (work on the 9 default values)
        norm_frame = ctk.CTkFrame(section_c)
        norm_frame.pack(fill=tk.X, padx=5, pady=5)
        ctk.CTkButton(norm_frame, text="Normalize Sum=1", command=lambda: self._normalize_values('sum')).pack(side=tk.LEFT, padx=2)
        ctk.CTkButton(norm_frame, text="Normalize L2=1", command=lambda: self._normalize_values('l2')).pack(side=tk.LEFT, padx=2)
        ctk.CTkButton(norm_frame, text="Reset Uniform (1/n)", command=self._normalize_values_uniform).pack(side=tk.LEFT, padx=2)

        # Apply-to-all + bar chart
        apply_frame = ctk.CTkFrame(section_c)
        apply_frame.pack(fill=tk.X, padx=5, pady=5)
        ctk.CTkButton(apply_frame, text="Apply to All Points", command=self._apply_defaults_to_all_points).pack(side=tk.LEFT, padx=2)

        # Bar chart (matplotlib, embedded)
        self.fig_orbital = Figure(figsize=(4, 2.5), dpi=80)
        self.ax_orbital = self.fig_orbital.add_subplot(111)
        self.canvas_orbital = FigureCanvasTkAgg(self.fig_orbital, master=section_c)
        self.canvas_orbital.get_tk_widget().pack(fill=tk.X, padx=5, pady=2)
        self._refresh_bar_chart()

        # === RIGHT PANEL - Plot Area ===
        self.fig = Figure(figsize=(8, 6), dpi=100)
        self.ax = self.fig.add_subplot(111)
        self.canvas = FigureCanvasTkAgg(self.fig, master=right_frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        self.toolbar = NavigationToolbar2Tk(self.canvas, right_frame)

        # Connect mouse events for drawing
        self.canvas.mpl_connect('button_press_event', self._on_canvas_click)
        self.canvas.mpl_connect('motion_notify_event', self._on_canvas_motion)
        # Connect pick event for per-point row selection
        self.canvas.mpl_connect('pick_event', self._on_plot_pick)

    def _build_dual_scroll_container(self, master, min_width=400):
        """Build a CTkFrame containing a Canvas + vertical & horizontal scrollbars.

        The outer CTkFrame is NOT gridded/packed here — the caller adds it to a
        parent (typically a PanedWindow pane). Returns ``(outer, inner)``:
        ``outer`` is the CTkFrame that should be added to the parent container;
        ``inner`` is the CTkFrame where children should be packed. The inner
        takes its natural size; vertical & horizontal overflow both become
        scrollable.
        """
        outer = ctk.CTkFrame(master)
        outer.grid_columnconfigure(0, weight=1, minsize=min_width - 20)
        outer.grid_rowconfigure(0, weight=1)

        canvas = tk.Canvas(outer, highlightthickness=0, bd=0)
        canvas.grid(row=0, column=0, sticky='nsew')

        v_scroll = ctk.CTkScrollbar(outer, orientation='vertical', command=canvas.yview)
        v_scroll.grid(row=0, column=1, sticky='ns')
        h_scroll = ctk.CTkScrollbar(outer, orientation='horizontal', command=canvas.xview)
        h_scroll.grid(row=1, column=0, sticky='ew')

        canvas.configure(yscrollcommand=v_scroll.set, xscrollcommand=h_scroll.set)

        # Inner frame holds the actual controls. Inner takes its natural size;
        # both vertical and horizontal overflow of the inner triggers the
        # corresponding scrollbar.
        inner = ctk.CTkFrame(canvas)
        win_id = canvas.create_window((0, 0), window=inner, anchor='nw')

        def _update_scrollregion(_event=None):
            canvas.configure(scrollregion=canvas.bbox('all'))

        # Update scrollregion whenever either the inner or canvas resizes
        canvas.bind('<Configure>', lambda _e: _update_scrollregion())
        inner.bind('<Configure>', lambda _e: _update_scrollregion())
        _update_scrollregion()

        # Mouse wheel: scroll vertical when hovering over the canvas
        def _on_wheel(event):
            if canvas.winfo_ismapped() and event.widget is canvas:
                # Windows: event.delta is +/-120 per notch. macOS/Linux may differ.
                if hasattr(event, 'delta') and event.delta:
                    canvas.yview_scroll(int(-event.delta / 120), 'units')
                elif event.num == 4:
                    canvas.yview_scroll(-1, 'units')
                elif event.num == 5:
                    canvas.yview_scroll(1, 'units')

        canvas.bind('<Enter>', lambda _e: canvas.bind_all('<MouseWheel>', _on_wheel))
        canvas.bind('<Leave>', lambda _e: canvas.unbind_all('<MouseWheel>'))

        return outer, inner

    def _load_kxkyeb_combined(self):
        """Single-button load: auto-detect (N,3) or (N,4) KxKyEb file."""
        path = filedialog.askopenfilename(filetypes=[
            ("Data files", "*.txt *.csv *.npy"),
            ("Text files", "*.txt"),
            ("CSV files", "*.csv"),
            ("NPY files", "*.npy"),
            ("All files", "*.*"),
        ])
        if not path:
            return
        try:
            ext = os.path.splitext(path)[1].lower()
            if ext == ".npy":
                data = np.load(path)
            elif ext == ".csv":
                data = np.loadtxt(path, delimiter=',')
            elif ext == ".txt":
                data = np.loadtxt(path)
            else:
                data = np.loadtxt(path)
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load file: {e}")
            return

        if data.ndim != 2:
            messagebox.showerror("Error",
                f"Expected 2D array with 3 or 4 columns, got ndim={data.ndim} shape={data.shape}")
            return

        n_cols = data.shape[1]
        if n_cols == 3:
            ok = messagebox.askokcancel(
                "Confirm interpretation",
                f"Loaded {data.shape[0]} rows x 3 columns.\n\n"
                "Interpret as (Kx, Ky, Eb)?\n\n"
                "(If your file is (Kx, Ky, Intensity), cancel and rename/reorder columns.)"
            )
            if not ok:
                return
            self.kx_grid = data[:, 0]
            self.ky_grid = data[:, 1]
            self.eb_data = data[:, 2]
            self.current_data = None
            self.has_intensity = False
            self.kx_status_label.configure(text=self._format_status(self.kx_grid, "Kx"))
            self.ky_status_label.configure(text=self._format_status(self.ky_grid, "Ky"))
            self.eb_status_label.configure(text=self._format_status(self.eb_data, "Eb"))
        elif n_cols == 4:
            self.kx_grid = data[:, 0]
            self.ky_grid = data[:, 1]
            self.eb_data = data[:, 2]
            self.current_data = data[:, 3]
            self.has_intensity = True
            self.kx_status_label.configure(text=self._format_status(self.kx_grid, "Kx"))
            self.ky_status_label.configure(text=self._format_status(self.ky_grid, "Ky"))
            self.eb_status_label.configure(text=self._format_status(self.eb_data, "Eb"))
            self.data_shape_label.configure(text=self._format_status(self.current_data, "Shape"))
        else:
            messagebox.showerror("Error",
                f"Expected 3 or 4 columns, got {n_cols}")
            return

        self._invalidate_interp_cache()
        self._update_target_shape()
        self._redraw_plot()

    def _load_matched_set(self):
        """Scan a directory and group files by shape into Kx/Ky/Eb/Intensity."""
        dirpath = filedialog.askdirectory()
        if not dirpath:
            return

        candidates = []
        for name in os.listdir(dirpath):
            ext = os.path.splitext(name)[1].lower()
            if ext not in (".npy", ".txt", ".csv"):
                continue
            candidates.append(os.path.join(dirpath, name))

        if not candidates:
            messagebox.showwarning("No data", "No .npy/.txt/.csv files in this directory.")
            return

        def _read(path):
            ext = os.path.splitext(path)[1].lower()
            if ext == ".npy":
                return np.load(path)
            elif ext == ".csv":
                return np.loadtxt(path, delimiter=',')
            else:
                return np.loadtxt(path)

        loaded = []
        for p in candidates:
            try:
                arr = _read(p)
            except Exception:
                continue
            loaded.append((p, os.path.basename(p).lower(), arr))

        if not loaded:
            messagebox.showwarning("No data", "No files could be read.")
            return

        shape_groups = {}
        for p, name, arr in loaded:
            if arr.ndim != 2:
                continue
            shape_groups.setdefault(arr.shape, []).append((p, name, arr))

        if not shape_groups:
            messagebox.showwarning("No data", "No 2D arrays found in directory.")
            return

        shape, group = max(shape_groups.items(), key=lambda kv: len(kv[1]))

        def classify(name):
            if "kx" in name:
                return "kx"
            if "ky" in name:
                return "ky"
            if "eb" in name or "e_" in name or "energy" in name or "binding" in name:
                return "eb"
            return "intensity"

        kx = ky = eb = intensity = None
        assigned_paths = {}
        for p, name, arr in group:
            kind = classify(name)
            if kind in assigned_paths:
                continue
            if kind == "kx":
                kx = arr; assigned_paths["kx"] = p
            elif kind == "ky":
                ky = arr; assigned_paths["ky"] = p
            elif kind == "eb":
                eb = arr; assigned_paths["eb"] = p
            else:
                intensity = arr; assigned_paths["intensity"] = p

        if kx is None or ky is None or eb is None:
            missing = [k for k, v in (("Kx", kx), ("Ky", ky), ("Eb", eb)) if v is None]
            messagebox.showwarning(
                "Incomplete set",
                f"Could not identify files for: {', '.join(missing)}\n"
                f"Found files: {[os.path.basename(p) for p, _, _ in group]}\n"
                "Rename files to contain 'kx', 'ky', 'eb' for auto-detection."
            )
            return

        self.kx_grid = kx
        self.ky_grid = ky
        self.eb_data = eb
        if intensity is not None:
            self.current_data = intensity
            self.has_intensity = True
        else:
            self.current_data = None
            self.has_intensity = False

        self.kx_status_label.configure(text=self._format_status(self.kx_grid, "Kx"))
        self.ky_status_label.configure(text=self._format_status(self.ky_grid, "Ky"))
        self.eb_status_label.configure(text=self._format_status(self.eb_data, "Eb"))
        if self.current_data is not None:
            self.data_shape_label.configure(text=self._format_status(self.current_data, "Shape"))
        else:
            self.data_shape_label.configure(text="Shape: --")

        self._invalidate_interp_cache()
        self._update_target_shape()
        self._redraw_plot()

        msg = f"Loaded {len(assigned_paths)} files (shape {shape})"
        if intensity is None:
            msg += "\nIntensity not detected - using intensity=0 for export."
        messagebox.showinfo("Loaded", msg)

    def _invalidate_interp_cache(self):
        """Invalidate cached interpolators; called whenever grid/intensity data changes."""
        self._cached_intensity_interp = None
        self._cached_intensity_key = None
        self._cached_eb_interp = None
        self._cached_eb_key = None

    @staticmethod
    def _format_status(arr, prefix):
        """Format a status label like 'Kx: (200,200) [-0.42, 0.53]'."""
        if arr is None:
            return f"{prefix}: --"
        try:
            vmin = float(np.min(arr))
            vmax = float(np.max(arr))
            return f"{prefix}: {arr.shape} [{vmin:.3f}, {vmax:.3f}]"
        except Exception:
            return f"{prefix}: {arr.shape}"

    def _get_axis_data(self, name):
        """Return the 2D meshgrid array for the named data axis ('Kx', 'Ky', 'Eb'), or None."""
        if name == 'Kx':
            return self.kx_grid
        if name == 'Ky':
            return self.ky_grid
        if name == 'Eb':
            return self.eb_data
        return None

    def _project_to_axis(self, kx_arr, ky_arr, eb_arr, axis):
        """Pick the right column from canonical (Kx, Ky, Eb) per-row arrays for plotting."""
        if axis == 'Kx':
            return np.asarray(kx_arr, dtype=float)
        if axis == 'Ky':
            return np.asarray(ky_arr, dtype=float)
        if axis == 'Eb':
            return np.asarray(eb_arr, dtype=float)
        return np.zeros_like(np.asarray(kx_arr, dtype=float))

    def _find_grid_index(self, px, py):
        """Find the nearest (i, j) grid index for a click at (px, py) in displayed coords.

        The click is interpreted in the current X/Y axis space (selected via the
        'Data X-axis' / 'Data Y-axis' menus). Returns ``(i, j)`` or ``None`` if
        either axis data is missing.
        """
        try:
            axis_x = self.intensity_x_var.get()
            axis_y = self.intensity_y_var.get()
        except Exception:
            axis_x, axis_y = 'Kx', 'Ky'
        coord_x = self._get_axis_data(axis_x)
        coord_y = self._get_axis_data(axis_y)
        if coord_x is None or coord_y is None:
            return None
        dx = coord_x - float(px)
        dy = coord_y - float(py)
        dist_sq = dx * dx + dy * dy
        flat_idx = int(np.argmin(dist_sq))
        return np.unravel_index(flat_idx, dist_sq.shape)

    def _extract_at_grid(self, i, j):
        """Return the canonical (Kx, Ky, Eb, Intensity) tuple at grid index (i, j)."""
        try:
            kx = float(self.kx_grid[i, j]) if self.kx_grid is not None else 0.0
        except Exception:
            kx = 0.0
        try:
            ky = float(self.ky_grid[i, j]) if self.ky_grid is not None else 0.0
        except Exception:
            ky = 0.0
        try:
            eb = float(self.eb_data[i, j]) if self.eb_data is not None else 0.0
        except Exception:
            eb = 0.0
        try:
            intensity = float(self.current_data[i, j]) if self.current_data is not None else 0.0
        except Exception:
            intensity = 0.0
        return (kx, ky, eb, intensity)

    def _on_axis_change(self):
        """Refresh the plot when Data X-axis or Data Y-axis selection changes."""
        # Invalidate the cached interpolators since the displayed axis space changed
        self._invalidate_interp_cache()
        self._redraw_plot()

    def _load_kx_mesh(self):
        """Load Kx meshgrid from file."""
        fmt = self.data_format_var.get()
        filter_pattern = f".{fmt}" if fmt in ["txt", "csv", "npy"] else "*"
        filetypes = [
            (f"{fmt.upper()} files", f"*{filter_pattern}"),
            ("Text files", "*.txt"),
            ("CSV files", "*.csv"),
            ("NPY files", "*.npy"),
            ("All files", "*.*")
        ]
        path = filedialog.askopenfilename(filetypes=filetypes)
        if not path:
            return
        try:
            if fmt == "npy":
                self.kx_grid = np.load(path)
            elif fmt == "csv":
                self.kx_grid = np.loadtxt(path, delimiter=',')
            else:
                self.kx_grid = np.loadtxt(path)
            self.kx_status_label.configure(text=self._format_status(self.kx_grid, "Kx"))
            self._update_target_shape()
            self._redraw_plot()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load Kx: {e}")

    def _load_ky_mesh(self):
        """Load Ky meshgrid from file."""
        fmt = self.data_format_var.get()
        filter_pattern = f".{fmt}" if fmt in ["txt", "csv", "npy"] else "*"
        filetypes = [
            (f"{fmt.upper()} files", f"*{filter_pattern}"),
            ("Text files", "*.txt"),
            ("CSV files", "*.csv"),
            ("NPY files", "*.npy"),
            ("All files", "*.*")
        ]
        path = filedialog.askopenfilename(filetypes=filetypes)
        if not path:
            return
        try:
            if fmt == "npy":
                self.ky_grid = np.load(path)
            elif fmt == "csv":
                self.ky_grid = np.loadtxt(path, delimiter=',')
            else:
                self.ky_grid = np.loadtxt(path)
            self.ky_status_label.configure(text=self._format_status(self.ky_grid, "Ky"))
            self._update_target_shape()
            self._redraw_plot()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load Ky: {e}")

    def _load_eb_mesh(self):
        """Load Eb (binding energy) meshgrid from file."""
        fmt = self.data_format_var.get()
        filter_pattern = f".{fmt}" if fmt in ["txt", "csv", "npy"] else "*"
        filetypes = [
            (f"{fmt.upper()} files", f"*{filter_pattern}"),
            ("Text files", "*.txt"),
            ("CSV files", "*.csv"),
            ("NPY files", "*.npy"),
            ("All files", "*.*")
        ]
        path = filedialog.askopenfilename(filetypes=filetypes)
        if not path:
            return
        try:
            if fmt == "npy":
                self.eb_data = np.load(path)
            elif fmt == "csv":
                self.eb_data = np.loadtxt(path, delimiter=',')
            else:
                self.eb_data = np.loadtxt(path)
            self.eb_status_label.configure(text=self._format_status(self.eb_data, "Eb"))
            self._update_target_shape()
            self._redraw_plot()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load Eb: {e}")

    def _load_intensity_data(self):
        """Load intensity (scalar band data) from file."""
        fmt = self.data_format_var.get()
        filter_pattern = f".{fmt}" if fmt in ["txt", "csv", "npy"] else "*"
        filetypes = [
            (f"{fmt.upper()} files", f"*{filter_pattern}"),
            ("Text files", "*.txt"),
            ("CSV files", "*.csv"),
            ("NPY files", "*.npy"),
            ("All files", "*.*")
        ]
        path = filedialog.askopenfilename(filetypes=filetypes)
        if not path:
            return
        try:
            if fmt == "npy":
                self.current_data = np.load(path)
            elif fmt == "csv":
                self.current_data = np.loadtxt(path, delimiter=',')
            else:
                self.current_data = np.loadtxt(path)

            self.data_shape_label.configure(text=self._format_status(self.current_data, "Shape"))
            self.has_intensity = True
            self._invalidate_interp_cache()
            self._update_target_shape()
            self._redraw_plot()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load intensity: {e}")

    def _update_target_shape(self):
        """Update target shape label based on loaded grids (deprecated; label removed in Round 2)."""
        pass

    def _create_basis_buttons(self):
        """Create orbital basis buttons."""
        for btn in self.basis_buttons:
            btn.destroy()
        self.basis_buttons.clear()

        for i, name in enumerate(self.basis_names):
            btn = ctk.CTkButton(self.basis_btn_frame, text=name, width=70,
                               command=lambda idx=i: self._select_basis(idx))
            btn.pack(side=tk.LEFT, padx=1)
            self.basis_buttons.append(btn)

    def _set_drawing_mode(self, mode):
        """Set the drawing mode."""
        self.drawing_mode = mode
        self.line_points = []
        self.ellipse_points = []
        self.line_preview_pts = []
        self.ellipse_preview_pts = []
        self.ellipse_2click_anchor = None
        self.drawing_mode_label.configure(text=f"Mode: {mode.upper()} - Click to define")

        for btn in [self.line_btn, self.ellipse_btn, self.point_btn]:
            btn.configure(fg_color="transparent")
        if mode == 'line':
            self.line_btn.configure(fg_color="#4CAF50")
        elif mode == 'ellipse':
            self.ellipse_btn.configure(fg_color="#4CAF50")
        elif mode == 'point':
            self.point_btn.configure(fg_color="#4CAF50")

        # Esc cancels an in-progress drawing
        try:
            self.parent.bind('<Escape>', lambda _e: self._cancel_drawing())
        except Exception:
            pass

    def _cancel_drawing(self):
        """Cancel the in-progress drawing (line / ellipse)."""
        if self.drawing_mode is None and not self.line_points and not self.ellipse_points and not self.line_preview_pts and not self.ellipse_preview_pts:
            return
        self.line_points = []
        self.ellipse_points = []
        self.line_preview_pts = []
        self.ellipse_preview_pts = []
        self.ellipse_2click_anchor = None
        if self.drawing_mode:
            self.drawing_mode_label.configure(text=f"Mode: {self.drawing_mode.upper()} - Cancelled, click to define")
        self._redraw_plot()

    def _clear_drawing(self):
        """Clear all drawings."""
        self.line_points = []
        self.ellipse_points = []
        self.line_preview_pts = []
        self.ellipse_preview_pts = []
        self.extracted_points = []
        self.per_point_orbital = []
        self.last_draw_batch = []
        self.drawing_mode = None
        self.drawing_mode_label.configure(text="Mode: None")
        self.extracted_count_label.configure(text="Extracted Points: 0")
        self.extracted_info_label.configure(text="Last: --")
        self._highlighted_point_idx = None
        self._refresh_treeview()
        self._redraw_plot()

    def _undo_last_draw(self):
        """Undo the last draw batch (one point, line, or ellipse)."""
        if not self.last_draw_batch:
            messagebox.showinfo("Undo", "Nothing to undo")
            return
        _, batch_pts = self.last_draw_batch.pop()
        # Remove points that match the batch (by exact (Kx, Ky) tuple)
        batch_keys = [(round(p[0], 9), round(p[1], 9)) for p in batch_pts]
        # Walk through extracted_points and per_point_orbital in lockstep, removing matches
        new_extracted = []
        new_orbital = []
        for i, p in enumerate(self.extracted_points):
            key = (round(p[0], 9), round(p[1], 9))
            if key not in batch_keys:
                new_extracted.append(p)
                if i < len(self.per_point_orbital):
                    new_orbital.append(self.per_point_orbital[i])
        self.extracted_points = new_extracted
        self.per_point_orbital = new_orbital
        self.extracted_count_label.configure(text=f"Extracted Points: {len(self.extracted_points)}")
        if self.extracted_points:
            last = self.extracted_points[-1]
            self.extracted_info_label.configure(
                text=f"Last: Kx={last[0]:.4f}, Ky={last[1]:.4f}, Eb={last[2]:.4f}, I={last[3]:.4f}")
        else:
            self.extracted_info_label.configure(text="Last: --")
        self._refresh_treeview()
        self._redraw_plot()

    def _delete_last_point(self):
        """Delete the most recent extracted point (single point)."""
        if not self.extracted_points:
            messagebox.showinfo("Delete", "No points to delete")
            return
        self.extracted_points.pop()
        if self.per_point_orbital:
            self.per_point_orbital.pop()
        # If the most recent batch was a single point, also drop it from history
        if self.last_draw_batch and self.last_draw_batch[-1][0] == 'point' and len(self.last_draw_batch[-1][1]) == 1:
            self.last_draw_batch.pop()
        self.extracted_count_label.configure(text=f"Extracted Points: {len(self.extracted_points)}")
        if self.extracted_points:
            last = self.extracted_points[-1]
            self.extracted_info_label.configure(
                text=f"Last: Kx={last[0]:.4f}, Ky={last[1]:.4f}, Eb={last[2]:.4f}, I={last[3]:.4f}")
        else:
            self.extracted_info_label.configure(text="Last: --")
        self._refresh_treeview()
        self._redraw_plot()

    def _on_canvas_click(self, event):
        """Handle canvas click for drawing."""
        if event.inaxes != self.ax:
            return

        x, y = event.xdata, event.ydata

        if self.drawing_mode == 'point':
            self._extract_point(x, y)
        elif self.drawing_mode == 'line':
            self._handle_line_click(x, y)
        elif self.drawing_mode == 'ellipse':
            if self.ellipse_mode.get() == '2click':
                self._handle_ellipse_2click(x, y)
            else:
                self._handle_ellipse_click(x, y)

    def _extract_point(self, x, y):
        """Extract a single point at click (x, y) in the displayed axis space.

        Snaps to the nearest grid point and reads the canonical (Kx, Ky, Eb, Intensity)
        tuple from there. The stored point is always (Kx, Ky, Eb, Intensity) regardless
        of which axes are currently displayed.
        """
        idx = self._find_grid_index(x, y)
        if idx is None:
            messagebox.showwarning("No data",
                                   "Load Kx, Ky (and Eb if you need it) meshes before drawing.")
            return
        i, j = idx
        pt = self._extract_at_grid(i, j)
        kx, ky, eb, intensity = pt
        self.extracted_points.append(pt)
        self.per_point_orbital.append(self._read_default_orbital_values())
        self.last_draw_batch.append(('point', [pt]))
        self.extracted_count_label.configure(text=f"Extracted Points: {len(self.extracted_points)}")
        self.extracted_info_label.configure(text=f"Last: Kx={kx:.4f}, Ky={ky:.4f}, Eb={eb:.4f}, I={intensity:.4f}")
        self._refresh_treeview()
        self._redraw_plot()

    def _on_canvas_motion(self, event):
        """Handle mouse motion for real-time preview and hover readout."""
        if event.inaxes != self.ax or event.xdata is None or event.ydata is None:
            return
        x, y = event.xdata, event.ydata
        if self.drawing_mode == 'line':
            self._update_line_preview(x, y)
        elif self.drawing_mode == 'ellipse':
            if self.ellipse_mode.get() == '2click':
                self._update_ellipse_2click_preview(x, y)
            else:
                self._update_ellipse_preview(x, y)
        # Always update hover readout (snaps to grid in displayed axis space)
        if hasattr(self, 'hover_label'):
            try:
                idx = self._find_grid_index(x, y)
                if idx is not None:
                    kx, ky, eb, intensity = self._extract_at_grid(*idx)
                    self.hover_label.configure(
                        text=f"Cursor: Kx={kx:.4f} Ky={ky:.4f}  Eb={eb:.4f}  I={intensity:.4f}"
                    )
            except Exception:
                pass

    def _handle_line_click(self, x, y):
        """Handle line clicks - need 2 points."""
        self.line_points.append((x, y))
        if len(self.line_points) == 1:
            self.drawing_mode_label.configure(text="Mode: LINE - Click end point")
        elif len(self.line_points) == 2:
            self._extract_line(self.line_points[0], self.line_points[1])
            self.line_points = []
            self.line_preview_pts = []
            self.drawing_mode_label.configure(text="Mode: LINE - Done, click for new line")

    def _update_line_preview(self, x, y):
        """Update line preview while moving mouse after first click."""
        if len(self.line_points) == 1:
            self.line_preview_pts = [self.line_points[0], (x, y)]
            self._redraw_plot()

    def _update_ellipse_preview(self, x, y):
        """Update ellipse preview while moving mouse after third click."""
        if len(self.ellipse_points) == 2:
            cx, cy = self.ellipse_points[0]
            mx, my = self.ellipse_points[1]
            mnx, mny = x, y
            a = np.sqrt((mx - cx)**2 + (my - cy)**2)
            b = np.sqrt((mnx - cx)**2 + (mny - cy)**2)
            angle = np.arctan2(my - cy, mx - cx)
            thetas = np.linspace(0, 2*np.pi, 50)
            x_pts = a * np.cos(thetas) * np.cos(angle) - b * np.sin(thetas) * np.sin(angle) + cx
            y_pts = a * np.cos(thetas) * np.sin(angle) + b * np.sin(thetas) * np.cos(angle) + cy
            self.ellipse_preview_pts = list(zip(x_pts, y_pts))
            self._redraw_plot()

    def _extract_line(self, p1, p2):
        """Extract points along a line in displayed axis space, snapped to grid."""
        x1, y1 = p1
        x2, y2 = p2

        n_points = self.n_line_points.get()
        t_vals = np.linspace(0, 1, n_points)

        new_pts = []
        for t in t_vals:
            px = x1 + t * (x2 - x1)
            py = y1 + t * (y2 - y1)
            idx = self._find_grid_index(px, py)
            if idx is None:
                # No data to snap to; skip this sample but continue the line
                continue
            pt = self._extract_at_grid(*idx)
            self.extracted_points.append(pt)
            self.per_point_orbital.append(self._read_default_orbital_values())
            new_pts.append(pt)
        self.last_draw_batch.append(('line', new_pts))

        self.extracted_count_label.configure(text=f"Extracted Points: {len(self.extracted_points)}")
        if new_pts:
            last = new_pts[-1]
            self.extracted_info_label.configure(text=f"Last: Kx={last[0]:.4f}, Ky={last[1]:.4f}, Eb={last[2]:.4f}, I={last[3]:.4f}")
        self._refresh_treeview()
        self._redraw_plot()

    def _interpolate_intensity(self, x, y):
        """Interpolate intensity at given (x, y) using a cached interpolator."""
        if self.current_data is None:
            return 0.0
        interp = self._get_intensity_interp()
        if interp is None:
            return 0.0
        return interp([[x, y]])[0]

    def _interpolate_eb(self, x, y):
        """Interpolate Eb at given (x, y) using a cached interpolator."""
        if self.eb_data is None:
            return 0.0
        interp = self._get_eb_interp()
        if interp is None:
            return 0.0
        return interp([[x, y]])[0]

    def _axis_coord(self, axis_name):
        """Return the grid array backing the given axis name (Kx/Ky/Eb), or None."""
        if axis_name == "Kx":
            return self.kx_grid
        if axis_name == "Ky":
            return self.ky_grid
        if axis_name == "Eb":
            return self.eb_data
        return None

    def _get_intensity_interp(self):
        """Return a cached RegularGridInterpolator over current_data, rebuilding only on cache miss."""
        from scipy.interpolate import RegularGridInterpolator
        if self.current_data is None:
            return None
        x_axis = self.intensity_x_var.get()
        y_axis = self.intensity_y_var.get()
        x_coord = self._axis_coord(x_axis)
        y_coord = self._axis_coord(y_axis)
        if x_coord is None or y_coord is None:
            return None
        key = (x_axis, y_axis, self.current_data.shape, self.current_data.ctypes.data)
        if self._cached_intensity_interp is not None and self._cached_intensity_key == key:
            return self._cached_intensity_interp
        try:
            x_min, x_max = float(x_coord.min()), float(x_coord.max())
            y_min, y_max = float(y_coord.min()), float(y_coord.max())
            interp = RegularGridInterpolator(
                (np.linspace(x_min, x_max, self.current_data.shape[0]),
                 np.linspace(y_min, y_max, self.current_data.shape[1])),
                self.current_data,
                method='linear',
                bounds_error=False,
                fill_value=0.0,
            )
            self._cached_intensity_interp = interp
            self._cached_intensity_key = key
            return interp
        except Exception:
            return None

    def _get_eb_interp(self):
        """Return a cached RegularGridInterpolator over eb_data, rebuilding only on cache miss."""
        from scipy.interpolate import RegularGridInterpolator
        if self.eb_data is None:
            return None
        x_axis = self.intensity_x_var.get()
        y_axis = self.intensity_y_var.get()
        x_coord = self._axis_coord(x_axis)
        y_coord = self._axis_coord(y_axis)
        if x_coord is None or y_coord is None:
            return None
        key = (x_axis, y_axis, self.eb_data.shape, self.eb_data.ctypes.data)
        if self._cached_eb_interp is not None and self._cached_eb_key == key:
            return self._cached_eb_interp
        try:
            x_min, x_max = float(x_coord.min()), float(x_coord.max())
            y_min, y_max = float(y_coord.min()), float(y_coord.max())
            interp = RegularGridInterpolator(
                (np.linspace(x_min, x_max, self.eb_data.shape[0]),
                 np.linspace(y_min, y_max, self.eb_data.shape[1])),
                self.eb_data,
                method='linear',
                bounds_error=False,
                fill_value=0.0,
            )
            self._cached_eb_interp = interp
            self._cached_eb_key = key
            return interp
        except Exception:
            return None

    def _handle_ellipse_click(self, x, y):
        """Handle ellipse clicks - need 3 points: center, major axis end, minor axis end."""
        self.ellipse_points.append((x, y))
        if len(self.ellipse_points) == 1:
            self.drawing_mode_label.configure(text="Mode: ELLIPSE - Click major axis end")
        elif len(self.ellipse_points) == 2:
            self.drawing_mode_label.configure(text="Mode: ELLIPSE - Click minor axis end")
        elif len(self.ellipse_points) == 3:
            self._extract_ellipse(self.ellipse_points)
            self.ellipse_points = []
            self.ellipse_preview_pts = []
            self.drawing_mode_label.configure(text="Mode: ELLIPSE - Done, click for new ellipse")

    def _handle_ellipse_2click(self, x, y):
        """Handle 2-click drag ellipse: first click = center, second click = bbox corner."""
        if self.ellipse_2click_anchor is None:
            self.ellipse_2click_anchor = (x, y)
            self.drawing_mode_label.configure(text="Mode: ELLIPSE - Drag to bounding box corner")
            return
        cx, cy = self.ellipse_2click_anchor
        ex, ey = x, y
        dx, dy = ex - cx, ey - cy
        a = max(abs(dx), abs(dy))
        b = min(abs(dx), abs(dy))
        angle = np.arctan2(dy, dx)
        # Synthesize three "user-clicked" points matching _extract_ellipse's contract
        major_end = (cx + a * np.cos(angle), cy + a * np.sin(angle))
        # minor axis end is perpendicular to major, length b
        minor_end = (cx + b * np.cos(angle + np.pi / 2),
                     cy + b * np.sin(angle + np.pi / 2))
        self._extract_ellipse([(cx, cy), major_end, minor_end])
        self.ellipse_2click_anchor = None
        self.ellipse_preview_pts = []
        self.drawing_mode_label.configure(text="Mode: ELLIPSE - Done, click center for new")

    def _update_ellipse_2click_preview(self, x, y):
        """Show bounding box preview after first click in 2-click ellipse mode."""
        if self.ellipse_2click_anchor is None:
            return
        cx, cy = self.ellipse_2click_anchor
        ex, ey = x, y
        # Render as a 4-point rectangle, distinct from the actual ellipse preview shape
        self.ellipse_preview_pts = [(cx, cy), (ex, cy), (ex, ey), (cx, ey), (cx, cy)]
        self._redraw_plot()

    def _extract_ellipse(self, points):
        """Extract points along an ellipse in displayed axis space, snapped to grid."""
        cx, cy = points[0]
        mx, my = points[1]  # major axis end
        mnx, mny = points[2]  # minor axis end

        a = np.sqrt((mx - cx)**2 + (my - cy)**2)  # semi-major
        b = np.sqrt((mnx - cx)**2 + (mny - cy)**2)  # semi-minor

        # Determine rotation angle
        angle = np.arctan2(my - cy, mx - cx)

        n_points = self.n_ellipse_points.get()
        thetas = np.linspace(0, 2*np.pi, n_points)

        new_pts = []
        for theta in thetas:
            # Ellipse point in local coords
            x_loc = a * np.cos(theta)
            y_loc = b * np.sin(theta)
            # Rotate
            x_rot = x_loc * np.cos(angle) - y_loc * np.sin(angle)
            y_rot = x_loc * np.sin(angle) + y_loc * np.cos(angle)
            # Translate to center — these are coords in the displayed axis space
            px = cx + x_rot
            py = cy + y_rot
            idx = self._find_grid_index(px, py)
            if idx is None:
                continue
            pt = self._extract_at_grid(*idx)
            self.extracted_points.append(pt)
            self.per_point_orbital.append(self._read_default_orbital_values())
            new_pts.append(pt)
        self.last_draw_batch.append(('ellipse', new_pts))

        self.extracted_count_label.configure(text=f"Extracted Points: {len(self.extracted_points)}")
        if new_pts:
            last = new_pts[-1]
            self.extracted_info_label.configure(text=f"Last: Kx={last[0]:.4f}, Ky={last[1]:.4f}, Eb={last[2]:.4f}, I={last[3]:.4f}")
        self._redraw_plot()

    def _redraw_plot(self):
        """Redraw the plot using the currently selected X/Y data axes."""
        self.ax.clear()

        axis_x = 'Kx'
        axis_y = 'Ky'
        try:
            axis_x = self.intensity_x_var.get()
            axis_y = self.intensity_y_var.get()
        except Exception:
            pass

        coord_x = self._get_axis_data(axis_x)
        coord_y = self._get_axis_data(axis_y)
        xlabel = f"{axis_x} (Å⁻¹)" if axis_x in ('Kx', 'Ky') else f"{axis_x} (eV)"
        ylabel = f"{axis_y} (Å⁻¹)" if axis_y in ('Kx', 'Ky') else f"{axis_y} (eV)"

        if coord_x is not None and coord_y is not None:
            extent = [float(coord_x.min()), float(coord_x.max()),
                       float(coord_y.min()), float(coord_y.max())]
            if self.current_data is not None:
                self.ax.imshow(self.current_data, origin='lower', aspect='auto',
                               cmap='viridis', extent=extent)
                self.ax.set_title('2D Band Data (Intensity)')
            else:
                self.ax.pcolormesh(coord_x, coord_y, np.zeros_like(coord_x), cmap='gray')
                self.ax.set_title('K-Space Grid')
            self.ax.set_xlabel(xlabel)
            self.ax.set_ylabel(ylabel)
        else:
            self.ax.set_xlabel(xlabel)
            self.ax.set_ylabel(ylabel)
            self.ax.set_title('No Data Loaded')

        # Draw extracted points in the current display coord system
        if self.extracted_points:
            pts = np.array(self.extracted_points)
            disp_x = self._project_to_axis(pts[:, 0], pts[:, 1], pts[:, 2], axis_x)
            disp_y = self._project_to_axis(pts[:, 0], pts[:, 1], pts[:, 2], axis_y)
            self.ax.scatter(disp_x, disp_y, c='red', s=15, alpha=0.8, zorder=5, label='Extracted')
            self.ax.legend()

        # Draw line preview while dragging (red dashed line)
        if self.line_preview_pts:
            if len(self.line_preview_pts) == 2:
                self.ax.plot([self.line_preview_pts[0][0], self.line_preview_pts[1][0]],
                            [self.line_preview_pts[0][1], self.line_preview_pts[1][1]],
                            'r--', linewidth=2, alpha=0.7, zorder=4)
                self.ax.plot(self.line_preview_pts[0][0], self.line_preview_pts[0][1], 'ro', markersize=10, zorder=6)
            elif len(self.line_preview_pts) == 1:
                self.ax.plot(self.line_preview_pts[0][0], self.line_preview_pts[0][1], 'ro', markersize=10, zorder=6)

        # Draw line anchor points
        if len(self.line_points) == 1:
            self.ax.plot(self.line_points[0][0], self.line_points[0][1], 'bo', markersize=10, zorder=6)

        # Draw ellipse preview while dragging (red dashed ellipse)
        if self.ellipse_preview_pts and len(self.ellipse_points) >= 2:
            ell_arr = np.array(self.ellipse_preview_pts)
            self.ax.plot(ell_arr[:, 0], ell_arr[:, 1], 'r--', linewidth=2, alpha=0.7, zorder=4)
            # Also draw anchor points
            for i, pt in enumerate(self.ellipse_points):
                color = 'g' if i == 0 else 'm' if i == 1 else 'c'
                marker = 'o' if i == 0 else 's' if i == 1 else 'D'
                self.ax.plot(pt[0], pt[1], f'{color}{marker}', markersize=10, zorder=6)
        elif self.ellipse_points:
            colors = ['g', 'm', 'c']
            markers = ['o', 's', 'D']
            for i, pt in enumerate(self.ellipse_points):
                self.ax.plot(pt[0], pt[1], f'{colors[i]}{markers[i]}', markersize=10, zorder=6)

        self.canvas.draw()

    def _export_kxkyeb(self):
        """Export extracted points as KxKyEb file (without intensity)."""
        if not self.extracted_points:
            messagebox.showwarning("Warning", "No points to export")
            return

        path = filedialog.asksaveasfilename(defaultextension=".txt",
                                            filetypes=[("Text files", "*.txt"),
                                                       ("CSV files", "*.csv"),
                                                       ("NPY files", "*.npy"),
                                                       ("All files", "*.*")])
        if not path:
            return

        data = np.array([(p[0], p[1], p[2]) for p in self.extracted_points])
        try:
            if path.endswith('.npy'):
                np.save(path, data)
            elif path.endswith('.csv'):
                np.savetxt(path, data, delimiter=',')
            else:
                np.savetxt(path, data)
            messagebox.showinfo("Success", f"Exported {len(self.extracted_points)} points (Kx, Ky, Eb)")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to export: {e}")

    def _export_kxkyeb_intensity(self):
        """Export extracted points as KxKyEb file with intensity."""
        if not self.extracted_points:
            messagebox.showwarning("Warning", "No points to export")
            return

        path = filedialog.asksaveasfilename(defaultextension=".txt",
                                            filetypes=[("Text files", "*.txt"),
                                                       ("CSV files", "*.csv"),
                                                       ("NPY files", "*.npy"),
                                                       ("All files", "*.*")])
        if not path:
            return

        data = np.array([(p[0], p[1], p[2], p[3]) for p in self.extracted_points])
        try:
            if path.endswith('.npy'):
                np.save(path, data)
            elif path.endswith('.csv'):
                np.savetxt(path, data, delimiter=',')
            else:
                np.savetxt(path, data)
            messagebox.showinfo("Success", f"Exported {len(self.extracted_points)} points (Kx, Ky, Eb, Intensity)")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to export: {e}")

    def _export_intensity(self):
        """Export extracted intensity values as a separate file."""
        if not self.extracted_points:
            messagebox.showwarning("Warning", "No points to export")
            return

        path = filedialog.asksaveasfilename(defaultextension=".txt",
                                            filetypes=[("Text files", "*.txt"),
                                                       ("CSV files", "*.csv"),
                                                       ("NPY files", "*.npy"),
                                                       ("All files", "*.*")])
        if not path:
            return

        # Export only intensity values (4th column of extracted_points)
        data = np.array([p[3] for p in self.extracted_points])
        try:
            if path.endswith('.npy'):
                np.save(path, data)
            elif path.endswith('.csv'):
                np.savetxt(path, data, delimiter=',')
            else:
                np.savetxt(path, data)
            messagebox.showinfo("Success", f"Exported {len(self.extracted_points)} intensity values")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to export: {e}")

    # ---------- Bundle / Workflow ----------

    def _bundle_dirname(self):
        """Timestamped subdir name with microsecond precision (Windows-safe)."""
        from datetime import datetime
        return "bundle_" + datetime.now().strftime("%Y%m%d_%H%M%S%f")

    def _collect_per_point_orbital(self) -> Optional[np.ndarray]:
        """Build the (N_points, n_orbitals) per-point orbital array.

        Returns None when no extracted points exist. Falls back to C-section defaults
        (broadcast across all points) when per_point_orbital is missing rows.
        Warns the user on length mismatch.
        """
        n_points = len(self.extracted_points)
        if n_points == 0:
            return None
        n_orbitals = len(self.basis_names)

        rows = list(self.per_point_orbital) if self.per_point_orbital else []
        if len(rows) < n_points:
            defaults = self._read_default_orbital_values()
            while len(rows) < n_points:
                rows.append(list(defaults))
            try:
                messagebox.showwarning(
                    "Orbital rows missing",
                    f"per_point_orbital had {len(self.per_point_orbital)} rows but "
                    f"{n_points} points exist. Filled missing rows with current "
                    "C-section defaults.",
                )
            except Exception:
                pass
        elif len(rows) > n_points:
            rows = rows[:n_points]

        arr = np.array(rows, dtype=float)
        if arr.shape[1] < n_orbitals:
            pad = np.zeros((arr.shape[0], n_orbitals - arr.shape[1]))
            arr = np.concatenate([arr, pad], axis=1)
        elif arr.shape[1] > n_orbitals:
            arr = arr[:, :n_orbitals]
        return arr

    def _write_bundle(self, bundle_dir):
        """Write the three data files + manifest.json into bundle_dir. Return a dict of POSIX paths.

        Keys in the returned dict: kxkyeb, basis, orbital_vectors, manifest, has_intensity.
        Missing entries are None.

        Round 2 change: orbital_vectors.txt is (N_points, n_orbitals) per-point format
        (row order aligned with KxKyEb.txt). Manifest gains 'orbital_format' field.
        """
        from pathlib import Path
        import json as _json
        os.makedirs(bundle_dir, exist_ok=True)
        result = {
            'kxkyeb': None, 'basis': None, 'orbital_vectors': None,
            'manifest': None, 'has_intensity': False,
            'n_points': 0, 'n_orbitals': len(self.basis_names),
        }

        # 1. KxKyEb.txt
        if self.extracted_points:
            arr = np.array(self.extracted_points)
            has_intensity = self.has_intensity
            kxkyeb_path = os.path.join(bundle_dir, "KxKyEb.txt")
            if has_intensity:
                np.savetxt(kxkyeb_path, arr)
            else:
                np.savetxt(kxkyeb_path, arr[:, :3])
            result['kxkyeb'] = Path(kxkyeb_path).as_posix()
            result['has_intensity'] = has_intensity
            result['n_points'] = len(self.extracted_points)

        # 2. basis.txt
        basis_path = os.path.join(bundle_dir, "basis.txt")
        with open(basis_path, 'w', encoding='utf-8') as f:
            for name in self.basis_names:
                f.write(str(name) + "\n")
        result['basis'] = Path(basis_path).as_posix()

        # 3. orbital_vectors.txt — per-point (N_points, n_orbitals), row-aligned with KxKyEb
        orbital_arr = self._collect_per_point_orbital()
        if orbital_arr is not None:
            ov_path = os.path.join(bundle_dir, "orbital_vectors.txt")
            np.savetxt(ov_path, orbital_arr)
            result['orbital_vectors'] = Path(ov_path).as_posix()
            result['orbital_shape'] = list(orbital_arr.shape)
            result['orbital_format'] = 'per_point'
        else:
            result['orbital_shape'] = None
            result['orbital_format'] = None

        # 4. manifest.json
        manifest = {
            'version': 1,
            'timestamp': self._bundle_dirname(),
            'has_intensity': result['has_intensity'],
            'n_points': result['n_points'],
            'n_orbitals': result['n_orbitals'],
            'basis': list(self.basis_names),
            'kx_range': [float(arr[:, 0].min()), float(arr[:, 0].max())] if self.extracted_points else None,
            'ky_range': [float(arr[:, 1].min()), float(arr[:, 1].max())] if self.extracted_points else None,
            'eb_range': [float(arr[:, 2].min()), float(arr[:, 2].max())] if self.extracted_points else None,
            'orbital_shape': result['orbital_shape'],
            'orbital_format': result['orbital_format'],
            'files': {
                'kxkyeb': result['kxkyeb'],
                'basis': result['basis'],
                'orbital_vectors': result['orbital_vectors'],
            },
        }
        manifest_path = os.path.join(bundle_dir, "manifest.json")
        with open(manifest_path, 'w', encoding='utf-8') as f:
            _json.dump(manifest, f, indent=2, ensure_ascii=False)
        result['manifest'] = Path(manifest_path).as_posix()
        return result

    def _export_bundle(self):
        """Export the current A/B/C state as a self-describing timestamped bundle directory."""
        parent = filedialog.askdirectory(title="Choose parent directory for bundle")
        if not parent:
            return
        bundle_name = self._bundle_dirname()
        bundle_dir = os.path.join(parent, bundle_name)
        if not self.extracted_points:
            if not messagebox.askokcancel(
                "Empty KxKyEb",
                "No KxKyEb points extracted yet. The bundle will skip KxKyEb.txt.\nContinue?"
            ):
                return
        try:
            paths = self._write_bundle(bundle_dir)
        except Exception as e:
            messagebox.showerror("Error", f"Failed to write bundle: {e}")
            return
        self._show_bundle_success(bundle_dir, paths)

    def _show_bundle_success(self, bundle_dir, paths):
        """Show a success dialog with the bundle path and an Open Folder action."""
        lines = [f"Bundle written to: {bundle_dir}", ""]
        for key, label in (('kxkyeb', 'KxKyEb'), ('basis', 'basis'),
                           ('orbital_vectors', 'orbital_vectors'), ('manifest', 'manifest')):
            p = paths.get(key)
            if p:
                lines.append(f"  {label}: {os.path.basename(p)}")
        messagebox.showinfo("Bundle Exported", "\n".join(lines))
        # Best-effort open in OS file explorer
        try:
            if sys.platform.startswith('win'):
                os.startfile(bundle_dir)  # type: ignore[attr-defined]
            elif sys.platform == 'darwin':
                os.system(f'open "{bundle_dir}"')
            else:
                os.system(f'xdg-open "{bundle_dir}"')
        except Exception:
            pass

    def _send_to_measurement(self):
        """Export bundle to a temp dir and create a new Measurement that references it.

        Dispatches to MeasurementManagerModule.add_measurement_obj if the manager
        window is open; otherwise persists to JSON via JSONHandler so the manager
        picks it up on next open.
        """
        # Guard: need at least one extracted point
        if not self.extracted_points:
            messagebox.showwarning(
                "No KxKyEb points",
                "Extract at least one point (point/line/ellipse) before sending to Measurement."
            )
            return

        # Name prompt
        default_name = f"External_{self._bundle_dirname()[7:]}"  # strip "bundle_"
        name = self._prompt_name(default_name)
        if name is None:
            return
        if not name.strip():
            name = default_name

        # Write bundle to a persistent temp directory (kept for later inspection)
        import tempfile
        parent_tmp = tempfile.mkdtemp(prefix="clotho_bundle_")
        bundle_name = self._bundle_dirname()
        bundle_dir = os.path.join(parent_tmp, bundle_name)
        try:
            paths = self._write_bundle(bundle_dir)
        except Exception as e:
            messagebox.showerror("Error", f"Failed to write bundle: {e}")
            return

        if paths.get('kxkyeb') is None:
            messagebox.showwarning(
                "Incomplete bundle",
                "Bundle has no KxKyEb file. Aborting send to Measurement."
            )
            return

        # Build Measurement
        m = self._build_measurement(name, paths)
        if m is None:
            return

        # Dispatch
        mgr = None
        if self.main_gui is not None and hasattr(self.main_gui, '_open_modules'):
            mgr = self.main_gui._open_modules.get("measurement_manager")
        if mgr is not None and hasattr(mgr, 'add_measurement_obj'):
            try:
                mgr.add_measurement_obj(m)
            except Exception as e:
                messagebox.showerror("Error", f"Manager add failed: {e}\nFalling back to JSON save.")
                mgr = None
        if mgr is None:
            # Fallback: persist to JSON directly
            try:
                existing = JSONHandler.load_measurements()
                existing.append(m)
                JSONHandler.save_measurements(existing)
                self.publish_event(
                    EventType.MEASUREMENT_CREATED,
                    {'measurement': m.to_dict(), 'source': 'external_file_generator'},
                )
            except Exception as e:
                messagebox.showerror("Error", f"JSON save failed: {e}")
                return

        # Try to surface the new measurement in the manager UI if it is open
        if mgr is not None and hasattr(mgr, '_show_measurement_details'):
            try:
                mgr._show_measurement_details(m)
                mgr.selected_id = m.id
            except Exception:
                pass

        messagebox.showinfo(
            "Sent to Measurement",
            f"New Measurement '{m.name}' (ID {m.id}) created.\n\n"
            f"Bundle: {bundle_dir}\n"
            f"  KxKyEb: {os.path.basename(paths['kxkyeb'])}\n"
            f"  basis: {os.path.basename(paths['basis'])}\n"
            f"  orbital_vectors: {os.path.basename(paths['orbital_vectors']) if paths.get('orbital_vectors') else '(skipped - no 2D shape)'}",
        )

    def _prompt_name(self, default_name):
        """Small modal to ask for the new measurement name. Returns str or None (cancelled)."""
        dialog = tk.Toplevel(self.parent)
        dialog.title("New Measurement Name")
        dialog.geometry("360x110")
        dialog.transient(self.parent)
        dialog.grab_set()

        tk.Label(dialog, text="Measurement name:").pack(pady=(10, 2))
        name_var = tk.StringVar(value=default_name)
        entry = tk.Entry(dialog, textvariable=name_var, width=40)
        entry.pack(pady=2)
        entry.focus_set()
        entry.selection_range(0, tk.END)

        result = {'name': None}
        def on_ok():
            result['name'] = name_var.get()
            dialog.destroy()
        def on_cancel():
            dialog.destroy()
        btn_frame = tk.Frame(dialog)
        btn_frame.pack(pady=8)
        tk.Button(btn_frame, text="OK", width=10, command=on_ok).pack(side=tk.LEFT, padx=4)
        tk.Button(btn_frame, text="Cancel", width=10, command=on_cancel).pack(side=tk.LEFT, padx=4)
        dialog.bind('<Return>', lambda e: on_ok())
        dialog.bind('<Escape>', lambda e: on_cancel())
        dialog.wait_window()
        return result['name']

    def _build_measurement(self, name, paths):
        """Construct a Measurement from the current state and bundle paths."""
        arr = np.array(self.extracted_points)
        kx = arr[:, 0]; ky = arr[:, 1]; eb = arr[:, 2]
        kx_min, kx_max = float(kx.min()), float(kx.max())
        ky_min, ky_max = float(ky.min()), float(ky.max())
        eb_min, eb_max = float(eb.min()), float(eb.max())
        # Step: estimate from median of successive differences
        def _step(a):
            if len(a) < 2:
                return 0.05
            d = np.diff(np.sort(a))
            d = d[d > 0]
            return float(np.median(d)) if len(d) else 0.05
        kx_step = _step(kx)
        ky_step = _step(ky)
        eb_step = _step(eb)

        m_id = JSONHandler.get_next_id()
        m = Measurement(
            id=m_id,
            name=name,
            mode='user_defined_range',
            mapping_type='deflector',
            params=MappingParameters(
                angle_start=kx_min, angle_end=kx_max, angle_step=kx_step,
                deflect_start=ky_min, deflect_end=ky_max, deflect_step=ky_step,
                Eb_start=eb_min, Eb_end=eb_max, Eb_step=eb_step,
                work_func=4.3, slit_angle=30.0,
            ),
            light_params=LightParameters(),  # use dataclass defaults (hv, azimuth, polType, ...)
            external_params=ExternalDataParameters(
                data_mode='kxky_energy',
                kxkyeb_file=paths.get('kxkyeb'),
                kxkyeb_format='txt',
                has_intensity=paths.get('has_intensity', False),
                kxkyeb_orbital_vector_file=paths.get('orbital_vectors'),
                kxkyeb_orbital_basis_file=paths.get('basis'),
            ),
            mcp_pixels=100,
            is_saved=False,
            is_simulated=False,
            parent_id=None,
        )
        return m

    def _select_basis(self, idx):
        """Select a basis block for editing."""
        for btn in self.basis_buttons:
            btn.configure(fg_color="transparent")

        if self.selected_basis_idx == idx:
            self.selected_basis_idx = None
        else:
            self.selected_basis_idx = idx
            self.basis_buttons[idx].configure(fg_color="#4CAF50")

    def _delete_selected_basis(self):
        """Delete the selected basis block."""
        if self.selected_basis_idx is None:
            messagebox.showwarning("Warning", "No block selected")
            return

        idx = self.selected_basis_idx
        del self.basis_names[idx]
        del self.basis_indices[idx]
        # Trim per_point_orbital columns and default values at the same index
        for row in self.per_point_orbital:
            if idx < len(row):
                del row[idx]
        if idx < len(self.default_orbital_values):
            del self.default_orbital_values[idx]
        self.selected_basis_idx = None
        self._create_basis_buttons()
        self._update_basis_preview()
        self._rebuild_value_entries()
        self._refresh_treeview()
        self._refresh_bar_chart()

    def _add_basis_block(self):
        """Add a new basis block."""
        dialog = tk.Toplevel(self.parent)
        dialog.title("Add Orbital Block")
        dialog.geometry("300x100")

        tk.Label(dialog, text="Orbital Name:").pack(pady=5)
        name_var = tk.StringVar()
        tk.Entry(dialog, textvariable=name_var, width=20).pack(pady=5)

        def on_add():
            name = name_var.get().strip()
            if name:
                self.basis_names.append(name)
                self.basis_indices.append(len(self.basis_indices) + 1)
                # Pad per_point_orbital with 0.0 for the new column
                for row in self.per_point_orbital:
                    row.append(0.0)
                # Pad default values with 0.0 to match
                self.default_orbital_values.append(0.0)
                self._create_basis_buttons()
                self._update_basis_preview()
                self._rebuild_value_entries()
                self._refresh_treeview()
                self._refresh_bar_chart()
                dialog.destroy()

        tk.Button(dialog, text="Add", command=on_add).pack(pady=5)

    def _load_basis_file(self):
        """Load basis names from file."""
        path = filedialog.askopenfilename(filetypes=[("Text files", "*.txt"),
                                                    ("All files", "*.*")])
        if not path:
            return

        try:
            with open(path, 'r') as f:
                names = [line.strip() for line in f if line.strip()]
            old_len = len(self.basis_names)
            new_len = len(names)
            self.basis_names = names
            self.basis_indices = list(range(1, len(names) + 1))
            # Resize per_point_orbital rows to new column count
            for row in self.per_point_orbital:
                if new_len > old_len:
                    row.extend([0.0] * (new_len - old_len))
                elif new_len < old_len:
                    del row[new_len:]
            # Resize default_orbital_values to new count (reset, since file load is wholesale)
            if new_len > old_len:
                self.default_orbital_values.extend([0.0] * (new_len - old_len))
            elif new_len < old_len:
                self.default_orbital_values = self.default_orbital_values[:new_len]
            self._create_basis_buttons()
            self._update_basis_preview()
            self._rebuild_value_entries()
            self._refresh_treeview()
            self._refresh_bar_chart()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load: {e}")

    def _save_basis_file(self):
        """Save basis names to file."""
        path = filedialog.asksaveasfilename(defaultextension=".txt",
                                           filetypes=[("Text files", "*.txt"),
                                                      ("All files", "*.*")])
        if not path:
            return

        try:
            with open(path, 'w') as f:
                for name in self.basis_names:
                    f.write(name + '\n')
            messagebox.showinfo("Success", f"Saved {len(self.basis_names)} basis names")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save: {e}")

    # ---------- Per-Point Orbital Table (Stage 4) ----------

    def _read_default_orbital_values(self) -> List[float]:
        """Return the C-section default values, padded/truncated to len(basis_names)."""
        n = len(self.basis_names)
        values = list(self.default_orbital_values[:n])
        if len(values) < n:
            values = values + [0.0] * (n - len(values))
        return values

    def _refresh_treeview(self) -> None:
        """Rebuild all Treeview rows from extracted_points + per_point_orbital."""
        if self.treeview_points is None:
            return
        # Preserve selection
        sel = self.treeview_points.selection()
        prev_idx = int(sel[0]) if sel else None
        # Update column headers in case basis_names changed
        expected_cols = ('#', 'Kx', 'Ky', 'Eb', 'I') + tuple(self.basis_names)
        if self.treeview_points['columns'] != expected_cols:
            self.treeview_points.configure(columns=expected_cols)
            for c in expected_cols:
                self.treeview_points.heading(c, text=c)
            self.treeview_points.column('#', width=30, anchor='e')
            self.treeview_points.column('Kx', width=70, anchor='e')
            self.treeview_points.column('Ky', width=70, anchor='e')
            self.treeview_points.column('Eb', width=70, anchor='e')
            self.treeview_points.column('I', width=70, anchor='e')
            for b in self.basis_names:
                self.treeview_points.column(b, width=55, anchor='e')
        # Clear rows
        for iid in self.treeview_points.get_children():
            self.treeview_points.delete(iid)
        # Re-insert
        n_basis = len(self.basis_names)
        for idx, pt in enumerate(self.extracted_points):
            kx, ky, eb, intensity = pt[:4]
            row = [str(idx), f"{kx:.4f}", f"{ky:.4f}", f"{eb:.4f}", f"{intensity:.4f}"]
            if idx < len(self.per_point_orbital):
                vals = self.per_point_orbital[idx]
            else:
                vals = [0.0] * n_basis
            if len(vals) < n_basis:
                vals = vals + [0.0] * (n_basis - len(vals))
            for v in vals[:n_basis]:
                row.append(f"{v:.4f}")
            self.treeview_points.insert('', 'end', iid=str(idx), values=row)
        # Restore selection
        if prev_idx is not None and str(prev_idx) in self.treeview_points.get_children():
            self.treeview_points.selection_set(str(prev_idx))
        # Sync extracted_count_label
        self.extracted_count_label.configure(text=f"Extracted Points: {len(self.extracted_points)}")
        # Bar chart reflects defaults (or per-point average if there are points)
        self._refresh_bar_chart()

    def _on_treeview_double_click(self, event) -> None:
        """Open an inline Entry on the clicked cell for editing."""
        if self.treeview_points is None:
            return
        region = self.treeview_points.identify('region', event.x, event.y)
        if region != 'cell':
            return
        row_id = self.treeview_points.identify_row(event.y)
        col_id = self.treeview_points.identify_column(event.x)  # like '#1', '#2', ...
        if not row_id or not col_id:
            return
        col_index = int(col_id.replace('#', '')) - 1
        # Column 0 is '#' (read-only); columns 1-4 are Kx,Ky,Eb,I (read-only here, edited by re-extraction)
        # Columns 5+ are per-point orbital — editable
        if col_index < 5:
            return
        bbox = self.treeview_points.bbox(row_id, col_id)
        if not bbox:
            return
        x, y, w, h = bbox
        current = self.treeview_points.set(row_id, col_id)
        entry = ttk.Entry(self.treeview_points, width=12)
        entry.insert(0, current)
        entry.select_range(0, tk.END)
        entry.focus_set()
        entry.place(x=x, y=y, width=w, height=h)

        def commit(_e=None):
            new_val = entry.get().strip()
            try:
                fval = float(new_val)
            except ValueError:
                entry.destroy()
                return
            self.treeview_points.set(row_id, col_id, f"{fval:.4f}")
            # Write back to per_point_orbital
            i = int(row_id)
            basis_col = col_index - 5
            if i < len(self.per_point_orbital):
                row = self.per_point_orbital[i]
                if basis_col < len(row):
                    row[basis_col] = fval
            entry.destroy()
            self._refresh_bar_chart()

        def cancel(_e=None):
            entry.destroy()

        entry.bind('<Return>', commit)
        entry.bind('<FocusOut>', commit)
        entry.bind('<Escape>', cancel)

    def _on_treeview_select(self, event=None) -> None:
        """Highlight the selected row's point on the plot."""
        if self.treeview_points is None:
            return
        sel = self.treeview_points.selection()
        if not sel:
            return
        try:
            self._highlighted_point_idx = int(sel[0])
        except ValueError:
            return
        self._redraw_plot()

    def _on_treeview_right_click(self, event) -> None:
        """Show the row context menu."""
        if self.treeview_points is None:
            return
        row_id = self.treeview_points.identify_row(event.y)
        if row_id:
            self.treeview_points.selection_set(row_id)
            try:
                self._treeview_context_menu.tk_popup(event.x_root, event.y_root)
            finally:
                self._treeview_context_menu.grab_release()

    def _treeview_delete_selected(self) -> None:
        """Delete the selected row from extracted_points + per_point_orbital."""
        if self.treeview_points is None:
            return
        sel = self.treeview_points.selection()
        if not sel:
            return
        idx = int(sel[0])
        if 0 <= idx < len(self.extracted_points):
            del self.extracted_points[idx]
        if 0 <= idx < len(self.per_point_orbital):
            del self.per_point_orbital[idx]
        self._highlighted_point_idx = None
        self._refresh_treeview()
        self._redraw_plot()

    def _on_plot_pick(self, event) -> None:
        """Map a matplotlib pick_event to a Treeview row by (Kx,Ky) match."""
        if self.treeview_points is None or not self.extracted_points:
            return
        if event.artist is None or event.ind is None or len(event.ind) == 0:
            return
        # event.ind may be a tuple; we use the first
        try:
            i = int(event.ind[0])
        except (TypeError, ValueError):
            return
        if 0 <= i < len(self.extracted_points):
            self.treeview_points.selection_set(str(i))
            self.treeview_points.see(str(i))

    def _import_orbital_csv(self) -> None:
        """Import per-point orbital values from a CSV/TXT of shape (N, n_orbitals)."""
        if not self.extracted_points:
            messagebox.showwarning("No points", "Extract points first before importing orbital values.")
            return
        path = filedialog.askopenfilename(filetypes=[("CSV/TXT/NPY", "*.csv *.txt *.npy"),
                                                    ("All files", "*.*")])
        if not path:
            return
        try:
            ext = os.path.splitext(path)[1].lower()
            if ext == ".npy":
                arr = np.load(path)
            elif ext == ".csv":
                arr = np.loadtxt(path, delimiter=',')
            else:
                arr = np.loadtxt(path)
        except Exception as e:
            messagebox.showerror("Error", f"Failed to read orbital file: {e}")
            return
        if arr.ndim != 2:
            messagebox.showerror("Error", f"Expected 2D array, got shape {arr.shape}")
            return
        n_pts = len(self.extracted_points)
        n_basis = len(self.basis_names)
        if arr.shape[0] != n_pts:
            messagebox.showerror("Row count mismatch",
                f"Orbital file has {arr.shape[0]} rows but you have {n_pts} extracted points.\n"
                f"Row order must match KxKyEb.txt.")
            return
        # Pad/truncate columns to basis count
        new_vals = []
        for r in arr:
            row = list(r)[:n_basis]
            if len(row) < n_basis:
                row = row + [0.0] * (n_basis - len(row))
            new_vals.append([float(v) for v in row])
        self.per_point_orbital = new_vals
        self._refresh_treeview()
        messagebox.showinfo("Imported",
            f"Imported {n_pts} rows x {n_basis} orbital values.")

    def _normalize_per_row(self) -> None:
        """Normalize each per_point_orbital row to L2 = 1 (or Sum=1 if all positive)."""
        if not self.per_point_orbital:
            return
        new_vals = []
        for row in self.per_point_orbital:
            arr = np.array(row, dtype=float)
            norm = np.sqrt(np.sum(arr ** 2))
            if norm > 0:
                arr = arr / norm
            new_vals.append(arr.tolist())
        self.per_point_orbital = new_vals
        self._refresh_treeview()

    def _reset_orbital_uniform(self) -> None:
        """Reset each row to uniform 1/n_orbitals."""
        if not self.per_point_orbital:
            return
        n = len(self.basis_names)
        if n == 0:
            return
        v = 1.0 / n
        self.per_point_orbital = [[v] * n for _ in self.per_point_orbital]
        self._refresh_treeview()

    def _clear_orbital(self) -> None:
        """Set all per_point_orbital rows to zero (extracted_points geometry preserved)."""
        n = len(self.basis_names)
        self.per_point_orbital = [[0.0] * n for _ in self.extracted_points]
        self._refresh_treeview()

    def _normalize_values_uniform(self) -> None:
        """Reset the C-section default values to uniform 1/n (also refreshes bar chart)."""
        n = max(1, len(self.basis_names))
        v = 1.0 / n
        self.default_orbital_values = [v] * n
        for entry in self.value_entries:
            entry.delete(0, tk.END)
            entry.insert(0, f"{v:.6f}")
        self._refresh_bar_chart()

    def _apply_defaults_to_all_points(self) -> None:
        """Broadcast the 9 current C-section default values to every per_point_orbital row."""
        if not self.extracted_points:
            try:
                messagebox.showinfo("Apply defaults", "No extracted points to apply to.")
            except Exception:
                pass
            return
        defaults = self._read_default_orbital_values()
        n = len(self.basis_names)
        if n == 0:
            return
        self.per_point_orbital = [list(defaults[:n]) for _ in self.extracted_points]
        self._refresh_treeview()

    def _refresh_bar_chart(self) -> None:
        """Redraw the Section C matplotlib bar chart of orbital values."""
        if not hasattr(self, 'fig_orbital') or self.fig_orbital is None:
            return
        # Decide values: prefer per-point average if there are points, else use 9 entries
        if self.per_point_orbital:
            try:
                stacked = np.array(self.per_point_orbital, dtype=float)
                values = np.mean(stacked, axis=0)
            except Exception:
                values = np.array(self._read_default_orbital_values(), dtype=float)
        else:
            values = np.array(self._read_default_orbital_values(), dtype=float)
        # Pad/truncate to basis length
        n = len(self.basis_names)
        if len(values) < n:
            values = np.concatenate([values, np.zeros(n - len(values))])
        values = values[:n]
        names = self.basis_names[:n]
        self.ax_orbital.clear()
        if n == 0:
            self.ax_orbital.set_axis_off()
            self.canvas_orbital.draw()
            return
        # Use viridis colormap
        try:
            cmap = matplotlib.colormaps['viridis']
        except (AttributeError, KeyError):
            from matplotlib import cm
            cmap = cm.viridis
        colors = [cmap(i / max(1, n - 1)) for i in range(n)]
        y_pos = np.arange(n)
        self.ax_orbital.barh(y_pos, values, color=colors)
        self.ax_orbital.set_yticks(y_pos)
        self.ax_orbital.set_yticklabels(names, fontsize=8)
        self.ax_orbital.invert_yaxis()
        self.ax_orbital.set_xlabel('value', fontsize=8)
        self.ax_orbital.tick_params(axis='x', labelsize=7)
        self.ax_orbital.set_title('Orbital weights', fontsize=9)
        self.ax_orbital.grid(True, axis='x', alpha=0.3)
        self.fig_orbital.tight_layout()
        self.canvas_orbital.draw()

    def _update_basis_preview(self):
        """Update the basis preview label."""
        preview = ", ".join(self.basis_names)
        self.basis_preview_label.configure(text=f"Preview: {preview}")

    def _rebuild_value_entries(self):
        """Rebuild the C-section value entry widgets to match len(self.basis_names).

        The authoritative source is `self.default_orbital_values` (synced from
        widget text on every change). Callers that mutate basis_names must also
        update this list (e.g. del/append at the same index) BEFORE calling
        this method, so the value-to-basis alignment is preserved.
        """
        # Destroy old widgets
        for e in getattr(self, 'value_entries', []):
            try:
                e.destroy()
            except Exception:
                pass
        self.value_entries = []
        # Build new widgets from default_orbital_values
        for i in range(len(self.basis_names)):
            entry = ctk.CTkEntry(self.values_frame, width=50, justify='center')
            v = self.default_orbital_values[i] if i < len(self.default_orbital_values) else 0.0
            entry.insert(0, f"{v:.6f}")
            entry.pack(side=tk.LEFT, padx=1)

            def _on_change(_e, idx=i):
                try:
                    self.default_orbital_values[idx] = float(_e.widget.get())
                except Exception:
                    self.default_orbital_values[idx] = 0.0
                self._refresh_bar_chart()

            entry.bind('<FocusOut>', _on_change)
            entry.bind('<Return>', _on_change)
            self.value_entries.append(entry)
        self._refresh_bar_chart()

    def _normalize_values(self, mode):
        """Normalize orbital values."""
        n = len(self.basis_names)
        values = np.array(self.default_orbital_values[:n] + [0.0] * max(0, n - len(self.default_orbital_values)),
                          dtype=float)

        if mode == 'sum':
            total = np.sum(np.abs(values))
            if total > 0:
                values = values / total
        elif mode == 'l2':
            norm = np.sqrt(np.sum(values**2))
            if norm > 0:
                values = values / norm

        self.default_orbital_values = list(values)
        for entry, val in zip(self.value_entries, values):
            entry.delete(0, tk.END)
            entry.insert(0, f"{val:.6f}")

        self._refresh_bar_chart()

    def on_open(self):
        """Called when module opens."""
        self._redraw_plot()

    def on_close(self):
        """Called when module closes."""
        self.cleanup()

# ============================================================================
# 29/32  clotho_gui/module_guis/playground_3d.py
# ============================================================================

"""
3D Playground module - Visualize lab frame, sample frame, and k-space.
Implements all functionality from arpes.py.
"""
import sys
import os

import tkinter as tk
from tkinter import ttk
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure
from mpl_toolkits.mplot3d import Axes3D
from matplotlib.animation import FuncAnimation
import matplotlib.ticker as mticker

from clotho_gui.module_guis.base_module import BaseModuleGUI
from shared.events import EventType
from shared.models import LightParameters


class Playground3DModule(BaseModuleGUI):
    """
    3D Visualization module for:
    - Lab frame geometry (light direction, polarization)
    - Sample frame (rotation angles)
    - K-space (momentum vectors)
    """

    def __init__(self, parent, main_gui):
        super().__init__(parent, main_gui)

        # Initialize arpes geometry
        self._init_arpes()

        # State flags
        self.playGroundOpened = False
        self.firstTimeDraw_sFS = True
        self.checkpoints = []  # Store checkpoint Fermi surface data
        self.animation_mode = 'static'  # 'static', 'mechanical', 'deflector', 'user_defined'

        self.create_widgets()
        self._subscribe_events()

    def _init_arpes(self):
        """Initialize the arpes geometry engine."""
        from module_guis.arpes import arpes

        # Get current config or use defaults
        hv = self.get_config('hv', 6.994)
        work_func = self.get_config('work_func', 4.3)
        azimuth = self.get_config('light_azimuth', -45.0)
        elevation = self.get_config('light_elevation', 0.0)
        roll = self.get_config('light_roll', 0.0)
        pol_type = self.get_config('light_polType', 'P')
        pol_chi = self.get_config('Pol_Chi', 45.0)
        pol_delta = self.get_config('Pol_delta', 90.0)
        slit = self.get_config('slit', 'x')
        omega = self.get_config('omega', 0.0)
        theta = self.get_config('theta', 0.0)
        phi = self.get_config('phi', 0.0)

        self.arpes_geo = arpes(
            hv=hv,
            work_func=work_func,
            light_azimuth=azimuth,
            light_elevation=elevation,
            light_roll=roll,
            light_polType=pol_type,
            Pol_Chi=pol_chi,
            Pol_delta=pol_delta,
            slit=slit,
            omega=omega,
            theta=theta,
            phi=phi
        )

        # Preview animation state
        self.preview_active = False
        self.preview_params = {}  # Stores angle range, Eb range, etc.
        self.external_K_data = None  # Stores external Kx, Ky, Kz, E data from external file imports
        self.has_external_data_mode = False  # True when external data type is not 'none'

    def create_widgets(self) -> None:
        """Create all module widgets."""
        # Main container
        main_container = tk.Frame(self.parent)
        main_container.pack(fill=tk.BOTH, expand=True)

        # Left control panel
        control_frame = tk.Frame(main_container, width=250)
        control_frame.pack(side=tk.LEFT, fill=tk.Y, padx=5, pady=5)
        control_frame.pack_propagate(False)

        # Light Parameters Section
        self._create_light_params_panel(control_frame)

        # Sample Rotation Section
        self._create_sample_rotation_panel(control_frame)

        # Slit and Analyzer Section
        self._create_slit_panel(control_frame)

        # View Controls
        self._create_view_controls(control_frame)

        # Action Buttons
        self._create_action_buttons(control_frame)

        # Right: Matplotlib canvas
        self._create_matplotlib_canvas(main_container)

    def _create_light_params_panel(self, parent):
        """Create light parameters control panel."""
        light_frame = tk.LabelFrame(parent, text="Light Parameters", font=("Arial", 10, "bold"))
        light_frame.pack(fill=tk.X, pady=5)

        # Photon energy (hv)
        tk.Label(light_frame, text="Photon Energy (eV):").pack(anchor=tk.W)
        self.hv_var = tk.DoubleVar(value=6.994)
        hv_spin = ttk.Spinbox(light_frame, from_=1.0, to=100.0, increment=0.001, textvariable=self.hv_var, width=15)
        hv_spin.pack(fill=tk.X)

        # Work function
        tk.Label(light_frame, text="Work Function (eV):").pack(anchor=tk.W)
        self.work_func_var = tk.DoubleVar(value=4.3)
        ttk.Spinbox(light_frame, from_=0.1, to=10.0, increment=0.1, textvariable=self.work_func_var, width=15).pack(fill=tk.X)

        # Azimuth
        tk.Label(light_frame, text="Azimuth (°):").pack(anchor=tk.W)
        self.azimuth_var = tk.DoubleVar(value=-45.0)
        ttk.Spinbox(light_frame, from_=-180, to=180, increment=0.5, textvariable=self.azimuth_var, width=15).pack(fill=tk.X)

        # Elevation
        tk.Label(light_frame, text="Elevation (°):").pack(anchor=tk.W)
        self.elevation_var = tk.DoubleVar(value=0.0)
        ttk.Spinbox(light_frame, from_=-90, to=90, increment=0.5, textvariable=self.elevation_var, width=15).pack(fill=tk.X)

        # Roll
        tk.Label(light_frame, text="Roll (°):").pack(anchor=tk.W)
        self.roll_var = tk.DoubleVar(value=0.0)
        ttk.Spinbox(light_frame, from_=-180, to=180, increment=0.5, textvariable=self.roll_var, width=15).pack(fill=tk.X)

        # Polarization type
        tk.Label(light_frame, text="Polarization:").pack(anchor=tk.W)
        self.pol_type_var = tk.StringVar(value='P')
        pol_menu = ttk.Combobox(light_frame, textvariable=self.pol_type_var,
                                values=['S', 'P', 'CL', 'CR', 'EP', 'UP', 'ISO'], state='readonly', width=13)
        pol_menu.pack(fill=tk.X)

        # Polarization Chi
        tk.Label(light_frame, text="Pol Chi (°):").pack(anchor=tk.W)
        self.pol_chi_var = tk.DoubleVar(value=45.0)
        ttk.Spinbox(light_frame, from_=0, to=90, increment=1, textvariable=self.pol_chi_var, width=15).pack(fill=tk.X)

        # Polarization Delta
        tk.Label(light_frame, text="Pol Delta (°):").pack(anchor=tk.W)
        self.pol_delta_var = tk.DoubleVar(value=90.0)
        ttk.Spinbox(light_frame, from_=-180, to=180, increment=1, textvariable=self.pol_delta_var, width=15).pack(fill=tk.X)

    def _create_sample_rotation_panel(self, parent):
        """Create sample rotation control panel."""
        sample_frame = tk.LabelFrame(parent, text="Sample Rotation", font=("Arial", 10, "bold"))
        sample_frame.pack(fill=tk.X, pady=5)

        # Omega
        tk.Label(sample_frame, text="Omega (°):").pack(anchor=tk.W)
        self.omega_var = tk.DoubleVar(value=0.0)
        ttk.Spinbox(sample_frame, from_=-180, to=180, increment=0.5, textvariable=self.omega_var, width=15).pack(fill=tk.X)

        # Theta
        tk.Label(sample_frame, text="Theta (°):").pack(anchor=tk.W)
        self.theta_var = tk.DoubleVar(value=0.0)
        ttk.Spinbox(sample_frame, from_=-180, to=180, increment=0.5, textvariable=self.theta_var, width=15).pack(fill=tk.X)

        # Phi
        tk.Label(sample_frame, text="Phi (°):").pack(anchor=tk.W)
        self.phi_var = tk.DoubleVar(value=0.0)
        ttk.Spinbox(sample_frame, from_=-180, to=180, increment=0.5, textvariable=self.phi_var, width=15).pack(fill=tk.X)

        # Sample size
        tk.Label(sample_frame, text="Sample Size:").pack(anchor=tk.W)
        self.sample_size_var = tk.DoubleVar(value=0.2)
        ttk.Spinbox(sample_frame, from_=0.01, to=1.0, increment=0.01, textvariable=self.sample_size_var, width=15).pack(fill=tk.X)

    def _create_slit_panel(self, parent):
        """Create slit and analyzer control panel."""
        slit_frame = tk.LabelFrame(parent, text="Analyzer Slit", font=("Arial", 10, "bold"))
        slit_frame.pack(fill=tk.X, pady=5)

        tk.Label(slit_frame, text="Slit Type:").pack(anchor=tk.W)
        self.slit_var = tk.StringVar(value='x')
        slit_menu = ttk.Combobox(slit_frame, textvariable=self.slit_var,
                                values=['x', 'y', 'xy'], state='readonly', width=13)
        slit_menu.pack(fill=tk.X)

        tk.Label(slit_frame, text="Slit Angle (°):").pack(anchor=tk.W)
        self.slit_angle_var = tk.DoubleVar(value=30.0)
        ttk.Spinbox(slit_frame, from_=1, to=90, increment=1, textvariable=self.slit_angle_var, width=15).pack(fill=tk.X)

    def _create_view_controls(self, parent):
        """Create view frame selection controls."""
        view_frame = tk.LabelFrame(parent, text="View Frame", font=("Arial", 10, "bold"))
        view_frame.pack(fill=tk.X, pady=5)

        self.view_frame_var = tk.StringVar(value='all')
        for frame in ['all', 'lab', 'sample', 'k-space']:
            tk.Radiobutton(view_frame, text=frame.capitalize(), variable=self.view_frame_var,
                          value=frame, command=self._update_visualization).pack(anchor=tk.W)

        tk.Label(view_frame, text="K-vector density (%):").pack(anchor=tk.W)
        self.kvec_density_var = tk.DoubleVar(value=1.0)
        ttk.Spinbox(view_frame, from_=0.1, to=10, increment=0.1, textvariable=self.kvec_density_var, width=15).pack(fill=tk.X)

    def _create_action_buttons(self, parent):
        """Create action buttons."""
        btn_frame = tk.Frame(parent)
        btn_frame.pack(fill=tk.X, pady=10)

        update_btn = tk.Button(btn_frame, text="Update Visualization", command=self._update_visualization, bg="#4CAF50", fg="white")
        update_btn.pack(fill=tk.X, pady=2)

        checkpoint_btn = tk.Button(btn_frame, text="Checkpoint", command=self._checkpoint, bg="#9C27B0", fg="white")
        checkpoint_btn.pack(fill=tk.X, pady=2)

        clear_cp_btn = tk.Button(btn_frame, text="Clear CPts", command=self._clear_checkpoints, bg="#f44336", fg="white")
        clear_cp_btn.pack(fill=tk.X, pady=2)

        save_btn = tk.Button(btn_frame, text="Save Figure", command=self._save_figure, bg="#FF9800", fg="white")
        save_btn.pack(fill=tk.X, pady=2)

    def _create_matplotlib_canvas(self, parent):
        """Create matplotlib figure embedded in tkinter."""
        canvas_frame = tk.Frame(parent)
        canvas_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        # Create figure with 3 subplots
        self.fig = Figure(figsize=(12, 5), dpi=100)
        self.ax_lab = self.fig.add_subplot(131, projection='3d')
        self.ax_sample = self.fig.add_subplot(132, projection='3d')
        self.ax_kspace = self.fig.add_subplot(133, projection='3d')

        self.canvas = FigureCanvasTkAgg(self.fig, master=canvas_frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        # Navigation toolbar
        self.toolbar = NavigationToolbar2Tk(self.canvas, canvas_frame)
        self.toolbar.update()

    def _subscribe_events(self) -> None:
        """Subscribe to events from other modules."""
        self.subscribe_event(EventType.LIGHT_PARAMS_CHANGED, self._on_geometry_changed)
        self.subscribe_event(EventType.SAMPLE_ROTATION_CHANGED, self._on_geometry_changed)
        self.subscribe_event(EventType.MEASUREMENT_SELECTED, self._on_measurement_selected)
        self.subscribe_event(EventType.PREVIEW_REQUESTED, self._on_preview_requested)
        self.subscribe_event(EventType.KSPACE_UPDATE, self._on_kspace_update)

    def _on_geometry_changed(self, event) -> None:
        """Handle geometry change events."""
        if 'light_params' in event.data:
            lp = event.data['light_params']
            self.hv_var.set(lp.get('hv', 6.994))
            self.azimuth_var.set(lp.get('light_azimuth', -45.0))
            self.elevation_var.set(lp.get('light_elevation', 0.0))
            self.pol_type_var.set(lp.get('light_polType', 'P'))
            self.pol_chi_var.set(lp.get('Pol_Chi', 45.0))
            self.pol_delta_var.set(lp.get('Pol_delta', 90.0))

        if 'sample_params' in event.data:
            sp = event.data['sample_params']
            self.omega_var.set(sp.get('omega', 0.0))
            self.theta_var.set(sp.get('theta', 0.0))
            self.phi_var.set(sp.get('phi', 0.0))

        self._sync_to_arpes()
        self._update_visualization()

    def _on_kspace_update(self, event) -> None:
        """Handle KSPACE_UPDATE event from Measurement Manager.

        Store external K data and redraw k-space visualization.
        Only redraws if has_external_data_mode is True (user_defined_range with external data).
        """
        self.external_K_data = {
            'Kx': event.data.get('Kx'),
            'Ky': event.data.get('Ky'),
            'Kz': event.data.get('Kz'),
            'E': event.data.get('E'),
        }

        # Redraw k-space with external data only if in external data mode
        if self.preview_active and self.has_external_data_mode:
            self._draw_kspace_frame()
            self.canvas.draw_idle()

    def _on_measurement_selected(self, event) -> None:
        """Handle measurement selection events."""
        measurement_id = event.data.get('measurement_id')
        if measurement_id is None:
            return

        # Try to load measurement data
        data = self.request_data_from('measurement_manager', f'measurement_{measurement_id}')
        if data:
            self._load_measurement_to_controls(data)

    def _on_preview_requested(self, event) -> None:
        """Handle PREVIEW_REQUESTED event from Measurement Manager."""
        measurement_data = event.data.get('measurement')
        if not measurement_data:
            return

        # Set animation mode based on mapping type
        mapping_type = measurement_data.get('mapping_type', 'mechanical')
        mode = measurement_data.get('mode', 'simulation_lab')
        params_data = measurement_data.get('params', {})
        light_data = measurement_data.get('light_params', {})

        if mode == 'user_defined_range':
            self.animation_mode = 'user_defined'
            # Check if external data mode is enabled
            external_params = measurement_data.get('external_params', {})
            data_mode = external_params.get('data_mode', 'none')
            self.has_external_data_mode = (data_mode != 'none')
        elif mapping_type == 'deflector':
            self.animation_mode = 'deflector'
            self.has_external_data_mode = False
        else:  # mechanical
            self.animation_mode = 'mechanical'
            self.has_external_data_mode = False

        # Store preview params for animation
        self.preview_params = {
            'angle_start': params_data.get('angle_start', -15.0),
            'angle_end': params_data.get('angle_end', 15.0),
            'angle_step': params_data.get('angle_step', 1.0),
            'Eb_start': params_data.get('Eb_start', -1.0),
            'Eb_end': params_data.get('Eb_end', 0.1),
            'theta': light_data.get('theta', 0.0),
            'phi': light_data.get('phi', 0.0),
            'hv': light_data.get('hv', 6.994),
            'work_func': params_data.get('work_func', 4.3),
            'slit': light_data.get('slit', 'x'),
        }

        # Load measurement parameters into controls
        self._load_measurement_to_controls(measurement_data)

        # Apply to arpes geometry
        self._sync_to_arpes()

        # Reset Fermi surface flag
        self.firstTimeDraw_sFS = True

        # Mark preview as active
        self.preview_active = True

        # Static display (no animation)
        self._run_preview_static()

    def _run_preview_static(self) -> None:
        """Static display for preview - no animation, just show current state."""
        if not self.preview_active:
            return

        pp = self.preview_params

        # Clear axes
        for ax in [self.ax_lab, self.ax_sample, self.ax_kspace]:
            ax.clear()

        # Setup axes
        self._setup_axis_lab()
        self._setup_axis_sample()
        self._setup_axis_kspace()

        if self.animation_mode == 'mechanical':
            # Mechanical: Sample at current rotation, Light+K vectors shown
            self._draw_lab_frame()
            self._draw_sample(which='lab', ax=self.ax_lab)
            self._draw_light(which='lab', ax=self.ax_lab)
            self._draw_analyser_slit(ax=self.ax_lab)

            self._draw_sample(which='sample', ax=self.ax_sample)
            self._draw_light(which='sample', ax=self.ax_sample)
            self._draw_electron_emission(ax=self.ax_sample)
            self._draw_emission_kvectors(ax=self.ax_sample)

        elif self.animation_mode in ['deflector', 'user_defined']:
            # Deflector/User: Sample static, K vectors shown
            self._draw_lab_frame_static()
            self._draw_sample(which='sample', ax=self.ax_sample)
            self._draw_light(which='sample', ax=self.ax_sample)
            self._draw_electron_emission(ax=self.ax_sample)
            self._draw_emission_kvectors(ax=self.ax_sample)

        else:
            # Static mode
            self._draw_lab_frame()
            self._draw_sample_frame()

        # K-space: draw Fermi surface
        self._draw_kspace_frame()
        self.canvas.draw_idle()

        # Publish KSPACE_UPDATE for Measurement Manager 2D diagram
        self._publish_kspace_update()

    def _draw_lab_frame_static(self) -> None:
        """Draw lab frame with sample and light both static."""
        ax = self.ax_lab
        self._setup_axis_lab()

        self._draw_sample(which='lab', ax=ax)
        self._draw_light(which='lab', ax=ax)
        self._draw_analyser_slit(ax=ax)

    def _publish_kspace_update(self) -> None:
        """Publish KSPACE_UPDATE event with current k-space data."""
        # For user_defined mode, generate k-space grid from preview_params
        if self.animation_mode == 'user_defined' and self.preview_params:
            pp = self.preview_params
            maxKvec = self.arpes_geo.angleMomentumFactor * np.sqrt(self.hv_var.get() - self.arpes_geo.work_func + self.arpes_geo.V0)

            # User-defined Kx range from angle_start/end
            kx_min = pp.get('angle_start', -1.0)
            kx_max = pp.get('angle_end', 1.0)
            # User-defined Ky range from deflect_start/end
            ky_min = pp.get('deflect_start', -1.0)
            ky_max = pp.get('deflect_end', 1.0)
            kx_step = (kx_max - kx_min) / 19 if kx_max != kx_min else 0.05
            ky_step = (ky_max - ky_min) / 19 if ky_max != ky_min else 0.05

            kx_range = np.arange(kx_min, kx_max + kx_step, kx_step)
            ky_range = np.arange(ky_min, ky_max + ky_step, ky_step)
            Kx_grid, Ky_grid = np.meshgrid(kx_range, ky_range)

            # Compute Kz from Fermi surface: Kz = sqrt(Kmax^2 - Kx^2 - Ky^2)
            Kmag_sq = Kx_grid**2 + Ky_grid**2
            Kz_grid_sq = maxKvec**2 - Kmag_sq
            Kz_grid = np.sqrt(np.maximum(Kz_grid_sq, 0))

            # Flatten for event
            Kx_flat = Kx_grid.flatten()
            Ky_flat = Ky_grid.flatten()
            Kz_flat = Kz_grid.flatten()
            E_flat = np.full_like(Kx_flat, self.hv_var.get() - self.arpes_geo.work_func)

            self.publish_event(EventType.KSPACE_UPDATE, {
                'Kx': Kx_flat,
                'Ky': Ky_flat,
                'Kz': Kz_flat,
                'E': E_flat,
            })
        elif self.arpes_geo.Kxyz is not None:
            self.publish_event(EventType.KSPACE_UPDATE, {
                'Kx': self.arpes_geo.Kx,
                'Ky': self.arpes_geo.Ky,
                'Kz': self.arpes_geo.Kz,
                'E': self.arpes_geo.E,
            })

    def _publish_config_changed(self) -> None:
        """Publish PLAYGROUND_CONFIG_CHANGED event when preview is active."""
        self.publish_event(EventType.PLAYGROUND_CONFIG_CHANGED, {
            'hv': self.hv_var.get(),
            'work_func': self.work_func_var.get(),
            'light_azimuth': self.azimuth_var.get(),
            'light_elevation': self.elevation_var.get(),
            'light_roll': self.roll_var.get(),
            'light_polType': self.pol_type_var.get(),
            'Pol_Chi': self.pol_chi_var.get(),
            'Pol_delta': self.pol_delta_var.get(),
            'slit': self.slit_var.get(),
            'slit_angle': self.slit_angle_var.get(),
            'omega': self.omega_var.get(),
            'theta': self.theta_var.get(),
            'phi': self.phi_var.get(),
            'Kx': self.arpes_geo.Kx,
            'Ky': self.arpes_geo.Ky,
        })

    def _load_measurement_to_controls(self, data: dict) -> None:
        """Load measurement data into control variables."""
        if 'light_params' in data:
            lp = data['light_params']
            self.hv_var.set(lp.get('hv', 6.994))
            self.azimuth_var.set(lp.get('light_azimuth', -45.0))
            self.elevation_var.set(lp.get('light_elevation', 0.0))
            self.roll_var.set(lp.get('light_roll', 0.0))
            self.pol_type_var.set(lp.get('light_polType', 'P'))
            self.pol_chi_var.set(lp.get('Pol_Chi', 45.0))
            self.pol_delta_var.set(lp.get('Pol_delta', 90.0))
            self.slit_var.set(lp.get('slit', 'x'))
            self.omega_var.set(lp.get('omega', 0.0))
            self.theta_var.set(lp.get('theta', 0.0))
            self.phi_var.set(lp.get('phi', 0.0))

        # Load params if available
        if 'params' in data:
            pp = data['params']
            if 'work_func' in pp:
                self.work_func_var.set(pp['work_func'])
            if 'slit_angle' in pp:
                self.slit_angle_var.set(pp['slit_angle'])

    def _sync_to_arpes(self) -> None:
        """Sync current control values to the arpes geometry object."""
        # Update light parameters
        self.arpes_geo.modify_light(
            hv=self.hv_var.get(),
            slit=self.slit_var.get(),
            light_polType=self.pol_type_var.get(),
            Pol_Chi=self.pol_chi_var.get(),
            Pol_delta=self.pol_delta_var.get(),
            light_roll=self.roll_var.get(),
            light_elevation=self.elevation_var.get(),
            light_azimuth=self.azimuth_var.get()
        )

        # Update sample rotation
        self.arpes_geo.modify_sampleRotation(
            omega=self.omega_var.get(),
            theta=self.theta_var.get(),
            phi=self.phi_var.get()
        )

        # Update sample size
        self.arpes_geo.update_sample8points6faces(
            sampleSize=self.sample_size_var.get()
        )

        # Update slit angle
        self.arpes_geo.slitAcceptedAngle = self.slit_angle_var.get() / 2

        # Update work function
        self.arpes_geo.work_func = self.work_func_var.get()

        # Update k-vectors
        self.arpes_geo.update_SampleRotationStatus()
        self.arpes_geo.update_EmissionKvectors()

        # Publish config changed event for other modules (Measurement Manager)
        if self.preview_active:
            self._publish_config_changed()

        # Debug
        # print(f"DEBUG: hv={self.arpes_geo.hv}, work_func={self.arpes_geo.work_func}")
        # print(f"DEBUG: Ekin = {self.arpes_geo.hv - self.arpes_geo.work_func}")
        # print(f"DEBUG: kmagnitude = {self.arpes_geo.angleMomentumFactor * np.sqrt(self.arpes_geo.hv - self.arpes_geo.work_func)}")
        # print(f"DEBUG: Kx range = [{self.arpes_geo.Kx.min()}, {self.arpes_geo.Kx.max()}]")

    def _update_visualization(self) -> None:
        """Update the 3D visualization."""
        # Sync controls to arpes object
        self._sync_to_arpes()

        # Reset Fermi surface flag so it redraws every time
        self.firstTimeDraw_sFS = True

        # Clear all axes
        for ax in [self.ax_lab, self.ax_sample, self.ax_kspace]:
            ax.clear()

        # Get view mode
        view_mode = self.view_frame_var.get()

        # Draw based on view mode
        if view_mode == 'all' or view_mode == 'lab':
            self._draw_lab_frame()

        if view_mode == 'all' or view_mode == 'sample':
            self._draw_sample_frame()

        if view_mode == 'all' or view_mode == 'k-space':
            self._draw_kspace_frame()

        self.canvas.draw_idle()

    def _draw_lab_frame(self) -> None:
        """Draw lab frame visualization."""
        ax = self.ax_lab

        # Setup axes
        self._setup_axis_lab()

        # Draw sample in lab frame
        self._draw_sample(which='lab', ax=ax)

        # Draw light
        self._draw_light(which='lab', ax=ax)

        # Draw analyzer slit
        self._draw_analyser_slit(ax=ax)

    def _draw_sample_frame(self) -> None:
        """Draw sample frame visualization."""
        ax = self.ax_sample

        # Setup axes
        self._setup_axis_sample()

        # Draw sample in sample frame
        self._draw_sample(which='sample', ax=ax)

        # Draw light in sample frame
        self._draw_light(which='sample', ax=ax)

        # Draw electron emission
        self._draw_electron_emission(ax=ax)

        # Draw electron emission k-vectors
        self._draw_emission_kvectors(ax=ax)

    def _draw_kspace_frame(self) -> None:
        """Draw k-space visualization."""
        ax = self.ax_kspace

        # Clear axes before drawing
        ax.clear()

        # Setup axes
        self._setup_axis_kspace()

        # If external K data is available and we're in user_defined mode with external data, use it
        if (self.external_K_data and self.external_K_data.get('Kx') is not None
                and self.animation_mode == 'user_defined' and self.has_external_data_mode):
            self._draw_external_kspace(ax=ax)
        # For user_defined mode without external data, draw the user-defined Kx/Ky grid on Fermi surface
        elif self.animation_mode == 'user_defined' and self.preview_params:
            self._draw_userdefined_kspace(ax=ax)
        else:
            # Draw Fermi surface (mechanical and deflector modes)
            self._draw_fermi_surface(ax=ax)

    def _setup_axis_lab(self) -> None:
        """Setup lab frame axis properties."""
        ax = self.ax_lab
        ax.set_xlim([-0.3, 1.0])
        ax.set_ylim([-0.3, 1.0])
        ax.set_zlim([-0.3, 1.0])
        ax.set_xlabel('X')
        ax.set_ylabel('Y')
        ax.set_zlabel('Z')
        ax.set_title('Lab Frame')
        ax.set_box_aspect((1, 1, 1))

        # Draw coordinate axes
        origins = np.zeros((3, 3))
        basis_vectors = np.eye(3)
        ax.quiver(*list(origins.T), *list(basis_vectors), color='k', length=0.8, normalize=True)
        ax.text(1.05, 0, 0, 'X', color='k')
        ax.text(0, 1.05, 0, 'Y', color='k')
        ax.text(0, 0, 1.05, 'Z', color='k')

    def _setup_axis_sample(self) -> None:
        """Setup sample frame axis properties."""
        ax = self.ax_sample
        ax.set_xlim([-0.3, 1.0])
        ax.set_ylim([-0.3, 1.0])
        ax.set_zlim([-0.3, 1.0])
        ax.set_xlabel("X'")
        ax.set_ylabel("Y'")
        ax.set_zlabel("Z'")
        ax.set_title('Sample Frame')
        ax.set_box_aspect((1, 1, 1))

        # Draw coordinate axes
        origins = np.zeros((3, 3))
        basis_vectors = np.eye(3)
        ax.quiver(*list(origins.T), *list(basis_vectors), color='r', length=0.8, normalize=True)
        ax.text(1.05, 0, 0, "X'", color='r')
        ax.text(0, 1.05, 0, "Y'", color='r')
        ax.text(0, 0, 1.05, "Z'", color='r')

    def _setup_axis_kspace(self) -> None:
        """Setup k-space axis properties."""
        ax = self.ax_kspace

        # Calculate k limits based on photon energy
        maxKvec = self.arpes_geo.angleMomentumFactor * np.sqrt(self.hv_var.get() - self.arpes_geo.work_func + self.arpes_geo.V0)

        ax.set_xlim([-maxKvec, maxKvec])
        ax.set_ylim([-maxKvec, maxKvec])
        ax.set_zlim([-maxKvec, maxKvec])
        ax.set_xlabel('Kx (Å$^{-1}$)')
        ax.set_ylabel('Ky (Å$^{-1}$)')
        ax.set_zlabel('Kz (Å$^{-1}$)')
        ax.set_title('K-space')
        ax.set_box_aspect((1, 1, 1))

    def _draw_sample(self, which='lab', ax=None) -> None:
        """Draw sample box."""
        if ax is None:
            ax = self.ax_lab if which == 'lab' else self.ax_sample

        if which == 'lab':
            points = self.arpes_geo.sample8points_rot
            basis_vectors = self.arpes_geo.R @ np.eye(3)
            axis_color = 'r'
            axis_prime = "'"
        else:  # sample
            points = self.arpes_geo.sample8points_rot_sample
            basis_vectors = self.arpes_geo.T @ np.eye(3)
            axis_color = 'k'
            axis_prime = ""

        # Draw edges
        edges = self.arpes_geo.getEdgesIndexOfPoints()
        for start, end in edges:
            ax.plot(*zip(points[start], points[end]), color='m', alpha=0.6)

        # Draw axes
        origins = np.zeros((3, 3))
        sample_size = self.sample_size_var.get()
        ax.quiver(*list(origins.T), *list(basis_vectors), color=axis_color, length=sample_size * 1.2, alpha=0.8)
        ax.text(*(basis_vectors[:, 0] * sample_size * 1.3), f"X{axis_prime}", color=axis_color)
        ax.text(*(basis_vectors[:, 1] * sample_size * 1.3), f"Y{axis_prime}", color=axis_color)
        ax.text(*(basis_vectors[:, 2] * sample_size * 1.3), f"Z{axis_prime}", color=axis_color)

        if which == 'sample':
            ax.text(*(basis_vectors[:, 1] * sample_size * 5), 'Electrons', color='k')

    def _draw_light(self, which='lab', ax=None) -> None:
        """Draw light propagation and polarization."""
        if ax is None:
            ax = self.ax_lab if which == 'lab' else self.ax_sample

        if which == 'lab':
            PropDir = self.arpes_geo.light_PropDir
            PolVec = self.arpes_geo.light_PolVec
        else:
            PropDir = self.arpes_geo.light_PropDir_sample
            PolVec = self.arpes_geo.light_PolVec_sample

        # Draw propagation direction
        ax.quiver(*list(-PropDir), *list(PropDir), color='purple', length=0.9, normalize=True)

        # Draw polarization waves
        waveLength_visual = self.arpes_geo.wavelength * 2e-4
        for r in np.linspace(0, waveLength_visual, 18):
            k = 2 * np.pi / waveLength_visual
            spacePhase = k * r
            Pr = np.real(np.exp(1j * spacePhase) * PolVec)
            if self.pol_type_var.get() in ['UP', 'ISO']:
                Pr_norm = 1
            else:
                Pr_norm = np.linalg.norm(Pr)
            ax.quiver(*list((r - 1) * PropDir), *list(Pr), color='orange',
                     length=waveLength_visual * Pr_norm, normalize=True, alpha=0.6)

        ax.text(*list(-PropDir * 1.1), f'{self.pol_type_var.get()} Light\nhv = {self.hv_var.get():.3f}eV', color='purple')

    def _draw_analyser_slit(self, ax=None) -> None:
        """Draw the analyzer slit."""
        if ax is None:
            ax = self.ax_lab

        slit_type = self.slit_var.get()

        # Draw analyzer surface
        u = np.linspace(0, np.pi, 50)
        v = np.linspace(0, np.pi, 50)
        u, v = np.meshgrid(u, v)

        x = 0.5 * np.sin(v) * np.cos(u)
        y = 0.5 * np.sin(v) * np.sin(u) + 1
        z = 0.5 * np.cos(v) + 0.25

        ax.plot_surface(x, y, z, color='cyan', alpha=0.3)
        ax.plot([0, 0], [1, 1.5], [0.25, 0.25], color='blue', linestyle='--')
        ax.text(0, 1.55, 0.25, 'Analyser', color='blue')

        # Draw slit indicator
        if slit_type == 'x':
            ax.plot([-0.2, 0.2], [1, 1], [0, 0], color='k', linestyle='-', linewidth=7)
            ax.text(0, 1, 0.1, 'Slit', color='k')
        elif slit_type == 'y':
            ax.plot([0, 0], [1, 1], [-0.2, 0.2], color='k', linestyle='-', linewidth=7)
            ax.text(0.1, 1, 0, 'Slit', color='k')
        elif slit_type == 'xy':
            r = np.linspace(0, 0.2, 50)
            t = np.linspace(0, 2 * np.pi, 50)
            r, t = np.meshgrid(r, t)
            x = r * np.cos(t)
            y = np.ones_like(r)
            z = r * np.sin(t)
            ax.plot_surface(x, y, z, color='k')

    def _draw_emission_kvectors(self, ax=None) -> None:
        """Draw emission k-vectors in sample frame."""
        if ax is None:
            ax = self.ax_sample

        Kx = self.arpes_geo.Kx
        Ky = self.arpes_geo.Ky
        Kz = self.arpes_geo.Kz

        maxKvec = self.arpes_geo.angleMomentumFactor * np.sqrt(self.hv_var.get() - self.arpes_geo.work_func + self.arpes_geo.V0)

        # Draw k-vectors grid
        density = self.kvec_density_var.get() / 100.0
        Kstep = max(1, int(np.sqrt(1 / density)))
        for i in range(0, Kx.shape[0], Kstep):
            for j in range(0, Kx.shape[1], Kstep):
                kvector = np.array([Kx[i, j], Ky[i, j], Kz[i, j]])
                ax.quiver(*list(np.zeros(3)), *list(kvector),
                         color='gray', length=np.linalg.norm(kvector) / maxKvec,
                         normalize=True, alpha=0.1)

    def _draw_userdefined_kspace(self, ax=None) -> None:
        """Draw user-defined Kx/Ky grid on Fermi surface in k-space.

        For each (Kx, Ky) point in user-defined grid, compute Kz from:
        Kz = sqrt(Kmax^2 - Kx^2 - Ky^2) at Eb=0 (Fermi surface)
        Points where Kx^2 + Ky^2 > Kmax^2 are outside the Fermi surface (Kz = None).
        """
        if ax is None:
            ax = self.ax_kspace

        maxKvec = self.arpes_geo.angleMomentumFactor * np.sqrt(self.hv_var.get() - self.arpes_geo.work_func + self.arpes_geo.V0)

        pp = self.preview_params
        # User-defined Kx range from angle_start/end
        kx_min = pp.get('angle_start', -1.0)
        kx_max = pp.get('angle_end', 1.0)
        # User-defined Ky range from deflect_start/end
        ky_min = pp.get('deflect_start', -1.0)
        ky_max = pp.get('deflect_end', 1.0)

        # Generate grid
        kx_step = (kx_max - kx_min) / 19 if kx_max != kx_min else 0.05
        ky_step = (ky_max - ky_min) / 19 if ky_max != ky_min else 0.05
        kx_range = np.arange(kx_min, kx_max + kx_step, kx_step)
        ky_range = np.arange(ky_min, ky_max + ky_step, ky_step)
        Kx_grid, Ky_grid = np.meshgrid(kx_range, ky_range)

        # Compute Kz from Fermi surface constraint: Kx^2 + Ky^2 + Kz^2 = Kmax^2
        # => Kz = sqrt(Kmax^2 - Kx^2 - Ky^2)
        Kmag_sq = Kx_grid**2 + Ky_grid**2
        Kz_grid_sq = maxKvec**2 - Kmag_sq
        # Points outside Fermi surface (Kz would be imaginary) get NaN
        Kz_grid = np.sqrt(np.maximum(Kz_grid_sq, 0))

        # Flatten for scatter plot
        Kx_flat = Kx_grid.flatten()
        Ky_flat = Ky_grid.flatten()
        Kz_flat = Kz_grid.flatten()

        # Draw the user-defined grid as red scatter points on Fermi surface
        ax.scatter(Kx_flat, Ky_flat, Kz_flat, color='red', s=3, alpha=0.8, label='User-defined K range')

        # Draw the Fermi surface sphere wireframe for reference
        u = np.linspace(0, 2 * np.pi, 30)
        v = np.linspace(0, np.pi, 15)
        sphere_x = maxKvec * np.outer(np.cos(u), np.sin(v))
        sphere_y = maxKvec * np.outer(np.sin(u), np.sin(v))
        sphere_z = maxKvec * np.outer(np.ones_like(u), np.cos(v))
        ax.plot_wireframe(sphere_x, sphere_y, sphere_z, color='gray', alpha=0.2)

        ax.set_xlabel('Kx (Å$^{-1}$)')
        ax.set_ylabel('Ky (Å$^{-1}$)')
        ax.set_zlabel('Kz (Å$^{-1}$)')
        ax.set_title('User-Defined K-space Grid (Eb=0)')

    def _draw_external_kspace(self, ax=None) -> None:
        """Draw k-space points from external data files.

        Draws the Kx, Ky, Kz points loaded from external files on the Fermi surface.
        """
        if ax is None:
            ax = self.ax_kspace

        ext_data = self.external_K_data
        if not ext_data or ext_data.get('Kx') is None:
            return

        Kx = ext_data.get('Kx')
        Ky = ext_data.get('Ky')
        Kz = ext_data.get('Kz')

        if Kx is None or Ky is None or Kz is None:
            return

        # Flatten arrays if needed
        Kx_flat = Kx.flatten() if hasattr(Kx, 'flatten') else np.array(Kx).flatten()
        Ky_flat = Ky.flatten() if hasattr(Ky, 'flatten') else np.array(Ky).flatten()
        Kz_flat = Kz.flatten() if hasattr(Kz, 'flatten') else np.array(Kz).flatten()

        # Draw external K points as red scatter
        ax.scatter(Kx_flat, Ky_flat, Kz_flat, color='red', s=5, alpha=0.8, label='External K data')

        # Draw the Fermi surface sphere wireframe for reference
        maxKvec = self.arpes_geo.angleMomentumFactor * np.sqrt(self.hv_var.get() - self.arpes_geo.work_func + self.arpes_geo.V0)
        u = np.linspace(0, 2 * np.pi, 30)
        v = np.linspace(0, np.pi, 15)
        sphere_x = maxKvec * np.outer(np.cos(u), np.sin(v))
        sphere_y = maxKvec * np.outer(np.sin(u), np.sin(v))
        sphere_z = maxKvec * np.outer(np.ones_like(u), np.cos(v))
        ax.plot_wireframe(sphere_x, sphere_y, sphere_z, color='gray', alpha=0.2)

        ax.set_xlabel('Kx (Å$^{-1}$)')
        ax.set_ylabel('Ky (Å$^{-1}$)')
        ax.set_zlabel('Kz (Å$^{-1}$)')
        ax.set_title('External K-space Data')

    def _draw_electron_emission(self, ax=None) -> None:
        """Draw electron emission direction."""
        if ax is None:
            ax = self.ax_sample

        if self.arpes_geo.Kxyz is not None:
            # Use a representative k-vector
            kvector = self.arpes_geo.Kxyz[:, 0]
            maxKvec = self.arpes_geo.angleMomentumFactor * np.sqrt(self.hv_var.get() - self.arpes_geo.work_func)

            ax.quiver(*list(np.zeros(3)), *list(kvector), color='green',
                     length=np.linalg.norm(kvector) / maxKvec, normalize=True)
            ax.text(*list(kvector * 1.05), 'Electron Emission', color='green')

    def _draw_fermi_surface(self, ax=None) -> None:
        """Draw Fermi surface detection sphere."""
        if ax is None:
            ax = self.ax_kspace

        maxKvec = self.arpes_geo.angleMomentumFactor * np.sqrt(self.hv_var.get() - self.arpes_geo.work_func + self.arpes_geo.V0)

        # Draw Fermi surface (E=0) scatter points
        Kx = self.arpes_geo.Kx
        Ky = self.arpes_geo.Ky
        Kz = self.arpes_geo.Kz
        E = self.arpes_geo.E

        fermi_mask = np.isclose(E, self.hv_var.get() - self.arpes_geo.work_func,
                                atol=abs(self.arpes_geo.Eb[1] - self.arpes_geo.Eb[0]) / self.arpes_geo.Epoints)
        ax.scatter(Kx[fermi_mask], Ky[fermi_mask], Kz[fermi_mask], color='red', s=1)

        # Draw checkpoint Fermi surfaces (historical red points)
        for cp in self.checkpoints:
            ax.scatter(cp['Kx'], cp['Ky'], cp['Kz'], color='blue', s=1, alpha=0.5)

        if self.firstTimeDraw_sFS:
            ax.text(0, 0, maxKvec * 1.05, 'Detection Surface (Eb=0)', color='k')

            # Draw detection sphere
            u = np.linspace(0, 2 * np.pi, 50)
            v = np.linspace(0, 0.5 * np.pi, 50)
            u, v = np.meshgrid(u, v)
            x = maxKvec * np.sin(v) * np.cos(u)
            y = maxKvec * np.sin(v) * np.sin(u)
            z = maxKvec * np.cos(v)
            ax.plot_surface(x, y, z, color='indigo', alpha=0.2)
            self.firstTimeDraw_sFS = False

    def _checkpoint(self) -> None:
        """Save current Fermi surface as a checkpoint (red points)."""
        Kx = self.arpes_geo.Kx
        Ky = self.arpes_geo.Ky
        Kz = self.arpes_geo.Kz
        E = self.arpes_geo.E

        fermi_mask = np.isclose(E, self.hv_var.get() - self.arpes_geo.work_func,
                                atol=abs(self.arpes_geo.Eb[1] - self.arpes_geo.Eb[0]) / self.arpes_geo.Epoints)

        self.checkpoints.append({
            'Kx': Kx[fermi_mask].copy(),
            'Ky': Ky[fermi_mask].copy(),
            'Kz': Kz[fermi_mask].copy()
        })
        print(f"Checkpoint saved. Total checkpoints: {len(self.checkpoints)}")

    def _clear_checkpoints(self) -> None:
        """Clear all saved checkpoints."""
        self.checkpoints.clear()
        print("All checkpoints cleared")

    def _save_figure(self) -> None:
        """Save current figure to file."""
        from tkinter import filedialog
        filename = filedialog.asksaveasfilename(defaultextension=".png",
                                                 filetypes=[("PNG files", "*.png"), ("PDF files", "*.pdf"), ("All files", "*.*")])
        if filename:
            self.fig.savefig(filename, dpi=300, bbox_inches='tight')
            print(f"Figure saved to {filename}")

    def _update_params_from_controls(self) -> None:
        """Update SharedConfig from control values."""
        self.update_config({
            'hv': self.hv_var.get(),
            'light_azimuth': self.azimuth_var.get(),
            'light_elevation': self.elevation_var.get(),
            'light_roll': self.roll_var.get(),
            'light_polType': self.pol_type_var.get(),
            'Pol_Chi': self.pol_chi_var.get(),
            'Pol_delta': self.pol_delta_var.get(),
            'slit': self.slit_var.get(),
            'omega': self.omega_var.get(),
            'theta': self.theta_var.get(),
            'phi': self.phi_var.get(),
        })

    def on_open(self) -> None:
        """Called when module is opened."""
        self.config.register_module("playground_3d")
        self.playGroundOpened = True
        self.firstTimeDraw_sFS = True
        self._update_visualization()

    def on_close(self) -> None:
        """Called when module is closed."""
        self.cleanup()
        self.playGroundOpened = False

    def refresh(self) -> None:
        """Refresh the visualization."""
        self._update_visualization()

# ============================================================================
# 30/32  clotho_gui/module_guis/postprocess.py
# ============================================================================

"""
Placeholder Post-Processing module - to be implemented.
"""
import tkinter as tk
from clotho_gui.module_guis.base_module import BaseModuleGUI


class PostProcessModule(BaseModuleGUI):
    """Post-processing and analysis module."""

    def create_widgets(self) -> None:
        label = tk.Label(self.parent, text="Post-Processing - Coming Soon", font=("Arial", 16))
        label.pack(pady=50, padx=50)

        tk.Label(self.parent, text="This module will provide:\n"
                                  "• Circular dichroism (CD) analysis\n"
                                  "• Visualization of results\n"
                                  "• Data export options",
                 font=("Arial", 12)).pack(pady=20)

    def on_open(self) -> None:
        self.config.register_module("postprocess")

    def on_close(self) -> None:
        self.cleanup()

# ============================================================================
# 31/32  clotho_gui/module_guis/__init__.py
# ============================================================================

# clotho_gui/module_guis/__init__.py
from clotho_gui.module_guis.base_module import BaseModuleGUI

__all__ = ['BaseModuleGUI']

# ============================================================================
# 32/32  clotho_gui/main_gui.py
# ============================================================================

"""
Main GUI for Clotho - modular launcher for all module GUIs.
Uses customtkinter for the main window.
"""
import sys
import os

# Add parent directory to path for imports

import customtkinter as ctk
from typing import Dict, Optional

from shared.config import SharedConfig
from shared.events import EventBus, EventType, Event
from shared.models import Measurement
from utils.json_handler import JSONHandler


class MainGUI:
    """
    Main GUI window that launches and manages module GUIs.
    Provides:
    - Module launcher sidebar
    - Central event coordination
    - SharedConfig initialization
    """

    def __init__(self, root: ctk.CTk):
        self.root = root
        self.root.title("Clotho - ARPES Matrix Element Simulation")
        self.root.geometry("1200x800")

        # Initialize shared systems
        self.config = SharedConfig()
        self.events = EventBus()

        # Track open modules
        self._open_modules: Dict[str, 'BaseModuleGUI'] = {}
        self._module_windows: Dict[str, ctk.CTkToplevel] = {}

        self._setup_ui()

        # Subscribe to global events for status updates
        self.events.subscribe_all(self._on_any_event)

    def _setup_ui(self) -> None:
        """Setup the main UI components."""
        # Configure grid
        self.root.grid_rowconfigure(0, weight=1)
        self.root.grid_columnconfigure(1, weight=1)

        # Create launcher sidebar
        self._create_launcher_panel()

        # Create main content area
        self._create_content_area()

        # Create status bar
        self._create_status_bar()

    def _create_launcher_panel(self) -> None:
        """Create left sidebar with module launch buttons."""
        sidebar = ctk.CTkFrame(self.root, width=200, corner_radius=0)
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_rowconfigure(6, weight=1)

        # Title
        title_label = ctk.CTkLabel(
            sidebar, text="Clotho",
            font=ctk.CTkFont(size=24, weight="bold")
        )
        title_label.grid(row=0, column=0, pady=20, padx=10)

        subtitle_label = ctk.CTkLabel(
            sidebar, text="ARPES Simulation",
            font=ctk.CTkFont(size=12)
        )
        subtitle_label.grid(row=1, column=0, pady=(0, 20), padx=10)

        # Module buttons
        modules = [
            ("3D Playground", "playground_3d", self._open_playground),
            ("Measurement Manager", "measurement_manager", self._open_measurement_manager),
            ("Simulation", "simulation", self._open_simulation),
            ("External File Generator", "external_file_generator", self._open_external_file_generator),
            ("TB -> A(k, Eb)", "tb_builder", self._open_tb_builder),
            ("Fitting", "fitting", self._open_fitting),
            ("Post-Processing", "postprocess", self._open_postprocess),
        ]

        for i, (label, module_id, callback) in enumerate(modules):
            btn = ctk.CTkButton(
                sidebar,
                text=label,
                font=ctk.CTkFont(size=14),
                command=callback,
                height=40,
                corner_radius=8
            )
            btn.grid(row=2 + i, column=0, pady=5, padx=20, sticky="ew")

        # Version info at bottom
        version_label = ctk.CTkLabel(
            sidebar, text="v1.0.0",
            font=ctk.CTkFont(size=10),
            text_color="gray"
        )
        version_label.grid(row=7, column=0, pady=10)

    def _create_content_area(self) -> None:
        """Create main content area with welcome message."""
        content = ctk.CTkFrame(self.root, corner_radius=0)
        content.grid(row=0, column=1, sticky="nsew")

        # Welcome message
        welcome_label = ctk.CTkLabel(
            content,
            text="Welcome to Clotho",
            font=ctk.CTkFont(size=32, weight="bold")
        )
        welcome_label.pack(pady=100)

        desc_label = ctk.CTkLabel(
            content,
            text="Select a module from the sidebar to begin.\n\n"
                 "• 3D Playground: Visualize lab/sample geometry\n"
                 "• Measurement Manager: Manage experiment configurations\n"
                 "• Simulation: Run matrix element calculations\n"
                 "• Post-Processing: Analyze simulation results",
            font=ctk.CTkFont(size=14),
            text_color="gray"
        )
        desc_label.pack()

    def _create_status_bar(self) -> None:
        """Create bottom status bar."""
        self.statusbar = ctk.CTkLabel(
            self.root,
            text="Ready",
            font=ctk.CTkFont(size=10),
            height=24,
            corner_radius=0
        )
        self.statusbar.grid(row=1, column=0, columnspan=2, sticky="ew")

    # --- Module Open Methods ---
    def _open_playground(self) -> None:
        self._open_module("3D Playground", "playground_3d")

    def _open_measurement_manager(self) -> None:
        self._open_module("Measurement Manager", "measurement_manager")

    def _open_simulation(self) -> None:
        self._open_module("Simulation", "simulation")

    def _open_external_file_generator(self) -> None:
        self._open_module("External File Generator", "external_file_generator")

    def _open_tb_builder(self) -> None:
        self._open_module("TB -> A(k, Eb)", "tb_builder")

    def _open_fitting(self) -> None:
        self._open_module("Fitting", "fitting")

    def _open_postprocess(self) -> None:
        self._open_module("Post-Processing", "postprocess")

    def _open_module(self, title: str, module_id: str) -> None:
        """Open a module GUI as a separate Toplevel window."""
        if module_id in self._module_windows:
            # Bring existing window to front
            self._module_windows[module_id].lift()
            return

        # Import module class dynamically
        module_class = self._get_module_class(module_id)
        if module_class is None:
            print(f"Module {module_id} not found")
            return

        # Create new Toplevel window
        window = ctk.CTkToplevel(self.root)
        window.title(title)
        window.geometry("1000x700")

        # Create module instance
        module = module_class(window, self)

        # Track window and module
        self._module_windows[module_id] = window
        self._open_modules[module_id] = module

        # Handle window close
        def on_close():
            module.on_close()
            self._module_windows.pop(module_id, None)
            self._open_modules.pop(module_id, None)
            window.destroy()

        window.protocol("WM_DELETE_WINDOW", on_close)

        # Initialize and show
        module.on_open()

    def _get_module_class(self, module_id: str):
        """Import and return the module class for the given module_id."""
        try:
            if module_id == "playground_3d":
                from module_guis.playground_3d import Playground3DModule
                return Playground3DModule
            elif module_id == "measurement_manager":
                from module_guis.measurement_manager import MeasurementManagerModule
                return MeasurementManagerModule
            elif module_id == "simulation":
                from module_guis.simulation import SimulationModule
                return SimulationModule
            elif module_id == "external_file_generator":
                from module_guis.external_file_generator import ExternalFileGeneratorModule
                return ExternalFileGeneratorModule
            elif module_id == "tb_builder":
                from module_guis.tb_gui import TBBuilderModule
                return TBBuilderModule
            elif module_id == "fitting":
                from module_guis.fitting_gui import FittingModule
                return FittingModule
            elif module_id == "postprocess":
                from module_guis.postprocess import PostProcessModule
                return PostProcessModule
        except ImportError as e:
            print(f"Could not import module {module_id}: {e}")
            # Module not implemented yet - create placeholder
            return self._create_placeholder_module
        return None

    def _create_placeholder_module(self, window, main_gui):
        """Create a placeholder module for unimplemented features."""
        import tkinter as tk
        from module_guis.base_module import BaseModuleGUI

        class PlaceholderModule(BaseModuleGUI):
            def create_widgets(self):
                label = tk.Label(self.parent, text="Module not yet implemented", font=("Arial", 16))
                label.pack(pady=50, padx=50)

            def on_open(self):
                self.config.register_module("placeholder")

            def on_close(self):
                self.cleanup()

        return PlaceholderModule(window, main_gui)

    def _on_any_event(self, event: Event) -> None:
        """Update status bar on events."""
        self.statusbar.configure(text=f"{event.source_module}: {event.event_type.name}")

    def run(self) -> None:
        """Start the main GUI event loop."""
        self.root.mainloop()


def main():
    """Entry point for the Clotho GUI."""
    # Set customtkinter appearance
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")

    # Create and run
    root = ctk.CTk()
    app = MainGUI(root)
    app.run()


if __name__ == "__main__":
    main()


# ------------------------------------------------------------------
# End of merged bodies.  Everything below here is the run-mode shim.
# ------------------------------------------------------------------
