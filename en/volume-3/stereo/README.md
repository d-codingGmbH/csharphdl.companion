# EX-197 · Processing stereo pairs with C# HDL

The `Book.EX197.Stereo` module takes the absolute values of two signed samples. The left lane occupies the low bits and the right lane the high bits. Both values travel together through two buffer stages. Without stalls, the sink takes the pair two cycles after acceptance.

| Project | Bits per lane | Width of `Data` and `Value` | Largest magnitude |
| --- | ---: | ---: | ---: |
| `stereo-8/` | 8 | 16 bits | 128 |
| `stereo-16/` | 16 | 32 bits | 32768 |

## Requirements

You need the .NET 10 SDK (tested with 10.0.403) and Python 3.10 or later. The Python check uses only the standard library. The following steps require no external EDA tools.

Keep the directory structure starting at this README. This folder contains both complete projects. The `NuGet.Config` file maps only `Book.Stereo` to the local source `packages/`, which contains `Book.Stereo.1.0.0.nupkg`. NuGet retrieves the nine SDK and system packages from [nuget.org](https://www.nuget.org/). The first restore needs internet access unless the packages are already cached.

The `files` section of `manifest.json` lists the SHA-256 digests of the distributed files. You can compare them with your local copies before the first build.

## Run one variant

Open a terminal in either `stereo-8/` or `stereo-16/`. For your first run, start with a project that has no existing `output/` directory. Run these four commands in order.

```sh
dotnet restore Consumer.csproj --locked-mode
dotnet build Consumer.csproj --no-restore
dotnet run --no-build -- stimuli.json output
python3 check.py output
```

The first command checks dependency resolution against `packages.lock.json`. During the build, `StereoWidth` in `Consumer.csproj` selects the matching module source from the package. `Program.cs` simulates the module with the inputs in `stimuli.json` and generates the HDL files. To run the other variant, switch to its project directory and repeat the four commands.

## Read the results

`check.py` compares the native port trace with the model in `probe.py`. Each edge has two observations in `output/frames.json`, one just before the edge and one after the signals settle. The terminal table gives the edge number and both magnitudes for each actual delivery. A transfer counts when `OutValid` and `OutReady` are both high just before the rising edge. At edge 18 synchronous reset discards two pending pairs.

Inspect the row for edge 28. Both lanes carry the magnitude of the most negative two’s complement value. With eight bits, −128 becomes the unsigned value 128. With sixteen bits, −32768 becomes 32768. In `stereo-8/` the output ends with

```text
PASS Stereo8 frames=64 transfers=15
```

In `stereo-16/` it ends with

```text
PASS Stereo16 frames=64 transfers=15
```

For the exports in `output/verilog/rtl/` and `output/vhdl/rtl/`, the script checks interface metadata, file lists and SHA-256 digests against `output/export.json`. It does not simulate the exported descriptions. Clock frequency, resource usage and behaviour on a physical board require separate experiments.

## Try an unsupported width

Run this negative test in the project where you already restored the packages.

```sh
dotnet build Consumer.csproj --no-restore -p:StereoWidth=12
```

The build should fail with `STEREO001`. The override applies only to this command. A regular build uses the width in the project file again.

## Licenses

© 2026 d-coding GmbH. The original code and example data use the [MIT license](MIT.txt). This guide uses [CC BY 4.0](CC-BY-4.0.txt). Third-party packages obtained through NuGet retain their respective licenses.
