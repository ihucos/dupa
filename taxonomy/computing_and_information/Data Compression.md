# Data Compression

Data compression is the process of encoding information using fewer bits than an unencoded representation would require. It is a fundamental technique in computing and information theory, enabling the storage and transmission of data at reduced cost. Compression exploits redundancy, patterns, and statistical regularities within data to produce a smaller representation that can later be decoded to recover the original or an approximation of it.

## Lossless and Lossy Compression

Compression methods fall into two broad categories. Lossless compression allows the original data to be reconstructed exactly from the compressed form. It is used where fidelity is essential, such as text files, executable programs, and financial records. Lossy compression, by contrast, discards some information to achieve higher compression ratios. The decoded result is an approximation of the original. This approach is common for multimedia, including digital images, audio, and video, where human perception tolerates certain losses that are difficult or impossible to notice.

## Information-Theoretic Foundations

The theoretical basis of data compression was established by Claude Shannon in his 1948 work on information theory. Shannon introduced the concept of entropy, a measure of the average uncertainty or information content in a source. The source coding theorem states that the entropy of a source sets a lower bound on the average number of bits per symbol achievable by any lossless coding scheme. This result defines the limits of compression and guides the design of practical algorithms. The related field of rate–distortion theory extends these ideas to lossy compression by quantifying the trade-off between compression rate and the fidelity of the reconstructed data.

## Common Lossless Techniques

Several lossless algorithms are widely used. Run-length encoding replaces sequences of repeated symbols with a count and the symbol, and is effective for data with long runs, such as simple graphics. Huffman coding assigns variable-length codes to symbols based on their frequencies, giving shorter codes to more common symbols. Arithmetic coding improves on this by encoding an entire message as a single fractional number, often achieving rates closer to the entropy limit. Dictionary-based methods, notably the Lempel–Ziv family, replace repeated substrings with references to earlier occurrences. The DEFLATE algorithm, used in the ZIP file format and gzip, combines Lempel–Ziv compression with Huffman coding.

## Lossy Techniques and Transforms

Lossy compression typically begins with a transform that concentrates information into a few significant coefficients. The discrete cosine transform is central to the JPEG image standard and to MPEG video compression. The discrete wavelet transform is used in JPEG 2000. After transformation, quantization reduces the precision of less important coefficients, and entropy coding compresses the result. In audio, perceptual models discard components that are masked by louder sounds or lie outside the range of human hearing, as in the MP3 and AAC formats. Video compression additionally exploits temporal redundancy by encoding differences between successive frames, using motion estimation and compensation.

## Applications and Trade-offs

Data compression underpins many everyday technologies. File archiving, network protocols, streaming media, and database storage all rely on it. The choice of method depends on the nature of the data and the requirements of the application. Key trade-offs include compression ratio, computational cost, latency, and the acceptable level of distortion. Lossless methods preserve data integrity but usually achieve lower ratios, while lossy methods achieve higher ratios at the cost of fidelity. Compression remains an active area of research, with ongoing work on algorithms for machine learning models, genomics, and other data-intensive domains.
