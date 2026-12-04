# Arrayed Waveguide Grating

An arrayed waveguide grating (AWG) is a planar photonic device that separates or combines optical signals according to wavelength. It is a form of diffraction grating implemented in integrated optics, in which the dispersive element is a set of closely spaced optical waveguides of graduated length rather than a ruled or etched surface. AWGs are widely used as wavelength multiplexers and demultiplexers in optical fiber communication networks, and they also serve as spectrometers and as components in integrated photonic circuits.

## Structure and Principle

An AWG consists of three principal parts: an input waveguide (or set of input waveguides), a free propagation region known as a slab coupler or star coupler, and an array of waveguides whose lengths differ by a fixed increment. A second slab coupler and output waveguides complete the device.

Light entering the first slab coupler diverges and illuminates the ends of the waveguide array. Each array waveguide carries the light to the second slab coupler. Because the waveguides differ in length, light traveling through adjacent guides accumulates a constant optical path difference. At the output, the fields from all the array guides interfere. Constructive interference occurs at a position that depends on wavelength, so different wavelengths focus at different points along the output edge of the second slab. Output waveguides placed at those focal points receive individual wavelength channels.

The governing relation for the central wavelength is mλ = n_c ΔL, where m is the diffraction order, λ is the wavelength in vacuum, n_c is the effective index of the array waveguides, and ΔL is the length increment between adjacent guides. The free spectral range, channel spacing, and resolution follow from this relation together with the geometry of the slab couplers.

## Fabrication

AWGs are fabricated with planar lightwave circuit techniques on substrates such as silicon, silica-on-silicon, indium phosphide, or silicon nitride. Silica-based devices deposited on silicon are the most common for telecommunications because of their low loss and good fiber compatibility. Indium phosphide allows monolithic integration with lasers, modulators, and detectors. More recent work uses silicon-on-insulator platforms to exploit high index contrast and compatibility with complementary metal-oxide-semiconductor processing, though the high contrast requires careful design to control polarization dependence and fabrication sensitivity.

## Characteristics

Key performance parameters include channel count, channel spacing, insertion loss, crosstalk, polarization dependence, and passband shape. Commercial devices commonly provide 40 to 96 channels at 100 GHz or 50 GHz spacing in the conventional fiber bands near 1550 nm. Insertion loss arises from waveguide propagation, bending, and coupling to the array and output guides. Crosstalk is governed by the accuracy of the phase errors in the array and by the focal spot quality. Because the effective index depends on polarization, AWGs often require special waveguide designs or compensation to align the responses of the two polarization states.

Temperature sensitivity is a notable limitation of silica AWGs, since the effective index changes with temperature and shifts the channel wavelengths. This is addressed by athermal designs that use compensating materials or by active temperature control.

## Applications

The dominant application is dense wavelength division multiplexing in metropolitan and long-haul optical networks, where a single AWG can multiplex many transmitter wavelengths onto one fiber and demultiplex them at the receiver. AWGs also appear in reconfigurable optical add-drop multiplexers, in optical cross-connects, and in passive optical networks. Outside communications, they are used in spectroscopy, optical sensing, and lab-on-chip systems where compact spectral separation is needed.

## Relation to Other Devices

The AWG is conceptually related to the diffraction grating and the echelle grating, sharing the use of interference among many paths to disperse light. It competes with thin-film filters and fiber Bragg gratings for multiplexing, offering advantages in channel count and planar integration, and with arrayed detector spectrometers where compactness matters. Its planar format makes it compatible with other photonic integrated components, which is a central reason for its continued development.
