// SPDX-License-Identifier: Apache-2.0

package kernelheaders

import "android/soong/android"

func init() {
	android.RegisterModuleType("mist_kernel_headers_prebuilt", kernelHeadersFactory)
}

// Implements the same header interface as LineageOS's kernel generator so
// Soong can select the prebuilt for existing header library dependencies.
type kernelHeaders struct {
	android.ModuleBase
	prebuilt   android.Prebuilt
	properties struct {
		Export_include_dirs []string
	}
	includeDirs android.Paths
}

func kernelHeadersFactory() android.Module {
	module := &kernelHeaders{}
	module.AddProperties(&module.properties)
	android.InitPrebuiltModuleWithoutSrcs(module)
	android.InitAndroidModule(module)
	return module
}

func (m *kernelHeaders) Name() string {
	return m.prebuilt.Name(m.ModuleBase.Name())
}

func (m *kernelHeaders) Prebuilt() *android.Prebuilt {
	return &m.prebuilt
}

func (m *kernelHeaders) GenerateAndroidBuildActions(ctx android.ModuleContext) {
	m.includeDirs = android.PathsForModuleSrc(ctx, m.properties.Export_include_dirs)
}

func (m *kernelHeaders) GeneratedHeaderDirs() android.Paths { return m.includeDirs }

func (m *kernelHeaders) GeneratedSourceFiles() android.Paths { return nil }

func (m *kernelHeaders) GeneratedDeps() android.Paths { return nil }

var _ android.SourceFileGenerator = (*kernelHeaders)(nil)
