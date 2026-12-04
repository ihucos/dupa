# Moran's I

Moran's I is a measure of spatial autocorrelation, quantifying the degree to which a variable's values at nearby locations resemble one another. Introduced by statistician Patrick Alfred Pierce Moran in 1950, it is one of the most widely used statistics in spatial analysis and geographic information science. Moran's I is applied throughout geography, epidemiology, criminology, economics, and remote sensing to test whether an observed spatial pattern is clustered, dispersed, or random.

## Definition and Formula

Moran's I is defined as:

I = (n / S₀) · [Σᵢ Σⱼ wᵢⱼ (xᵢ − x̄)(xⱼ − x̄)] / [Σᵢ (xᵢ − x̄)²]

where n is the number of spatial units, xᵢ is the value of the variable at location i, x̄ is the mean of the variable, wᵢⱼ is the spatial weight expressing the relationship between locations i and j, and S₀ is the sum of all weights. The weights are typically derived from a spatial weights matrix constructed using contiguity (shared borders), distance thresholds, or k-nearest neighbors.

## Interpretation

Moran's I values typically range between −1 and +1, though the bounds are not strictly fixed and depend on the weight matrix. A value near +1 indicates strong positive spatial autocorrelation: similar values cluster together, producing a patchy or segregated pattern. A value near −1 indicates strong negative spatial autocorrelation, sometimes called a checkerboard pattern, in which neighboring locations tend to have dissimilar values. A value near zero suggests spatial randomness, with no systematic relationship between location and value.

Because the expected value of Moran's I under the null hypothesis of spatial randomness is approximately −1/(n − 1), even random data yield slightly negative values, especially for small samples. Significance is assessed through a z-score computed from the observed value, the expected value, and the variance of the statistic, which can be derived under either a normality or a randomization assumption. A statistically significant positive z-score indicates clustering; a significant negative z-score indicates dispersion.

## Local Moran's I

The global Moran's I summarizes the entire study area with a single value and can mask local variations. To address this, Luc Anselin proposed the Local Indicator of Spatial Association (LISA), commonly called local Moran's I. The local version decomposes the global statistic into contributions from each location, allowing the identification of hot spots, cold spots, and spatial outliers—locations whose values differ markedly from their neighbors. Local Moran's I is often visualized on a LISA cluster map, which classifies each unit as high-high, low-low, high-low, or low-high.

## Assumptions and Limitations

Moran's I assumes a well-specified spatial weights matrix; results can change substantially with different definitions of neighborhood. It measures only linear association and is sensitive to outliers and to the presence of global trends, which can inflate apparent autocorrelation. The statistic also assumes that the underlying process is stationary across the study area, an assumption rarely met in practice.

## Applications

In geographic information systems and remote sensing, Moran's I is used to detect clustering in phenomena such as disease incidence, crime, property values, land cover, and vegetation indices. It supports exploratory spatial data analysis, informs the specification of spatial regression models such as the spatial lag and spatial error models, and provides a diagnostic for residual autocorrelation. Alongside Geary's C and the Getis-Ord statistics, Moran's I remains a foundational tool of spatial statistics.
