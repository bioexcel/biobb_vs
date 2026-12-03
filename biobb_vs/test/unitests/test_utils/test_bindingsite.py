# type: ignore
import shutil
import zipfile
from pathlib import Path
import pytest
from biobb_common.tools import test_fixtures as fx
from biobb_vs.utils.bindingsite import bindingsite


class TestBindingSite():
    def setup_class(self):
        fx.test_setup(self, 'bindingsite')

    def teardown_class(self):
        fx.test_teardown(self)
        pass

    def test_bindingsite(self):
        bindingsite(properties=self.properties, **self.paths)
        assert fx.not_empty(self.paths['output_pdb_path'])
        assert fx.equal(self.paths['output_pdb_path'], self.paths['ref_output_pdb_path'])

    def test_bindingsite_member_without_ca(self):
        # A cluster member without CA atoms is skipped: the binding site is the same as without it
        clusters_zip = str(Path(self.properties['path']) / 'clusters_member_without_ca.zip')
        shutil.copy(self.paths['input_clusters_zip'], clusters_zip)
        with zipfile.ZipFile(clusters_zip, 'a') as zf:
            pdb_lines = zf.read('2vgb.pdb').decode().splitlines(keepends=True)
            zf.writestr('noca.pdb', ''.join(line for line in pdb_lines if not (line.startswith('ATOM') and line[12:16] == ' CA ')))
        paths = dict(self.paths, input_clusters_zip=clusters_zip,
                     output_pdb_path=str(Path(self.properties['path']) / 'output_bindingsite_member_without_ca.pdb'))
        bindingsite(properties=self.properties, **paths)
        assert fx.not_empty(paths['output_pdb_path'])
        assert fx.equal(paths['output_pdb_path'], paths['ref_output_pdb_path'])

    def test_bindingsite_all_ligands(self):
        # max_num_ligands 0 uses all the ligands: the 4 PGA of the test cluster, as the reference
        paths = dict(self.paths, output_pdb_path=str(Path(self.properties['path']) / 'output_bindingsite_all_ligands.pdb'))
        bindingsite(properties=dict(self.properties, max_num_ligands=0), **paths)
        assert fx.not_empty(paths['output_pdb_path'])
        assert fx.equal(paths['output_pdb_path'], paths['ref_output_pdb_path'])

    def test_bindingsite_two_chains(self):
        # Only the first chain of the input structure is used: a copy of it as chain B changes nothing
        with open(self.paths['input_pdb_path']) as f:
            atom_lines = [line for line in f if line.startswith(('ATOM', 'HETATM'))]
        input_pdb = str(Path(self.properties['path']) / 'bindingsite_two_chains.pdb')
        with open(input_pdb, 'w') as f:
            f.writelines(atom_lines + [line[:21] + 'B' + line[22:] for line in atom_lines] + ['END\n'])
        paths = dict(self.paths, input_pdb_path=input_pdb,
                     output_pdb_path=str(Path(self.properties['path']) / 'output_bindingsite_two_chains.pdb'))
        bindingsite(properties=self.properties, **paths)
        assert fx.not_empty(paths['output_pdb_path'])
        assert fx.equal(paths['output_pdb_path'], paths['ref_output_pdb_path'])

    def test_bindingsite_no_ligand(self):
        # No cluster member has the ligand: the block stops instead of writing an empty binding site
        clusters_zip = str(Path(self.properties['path']) / 'clusters_no_ligand.zip')
        with zipfile.ZipFile(self.paths['input_clusters_zip']) as zin, zipfile.ZipFile(clusters_zip, 'w') as zout:
            zout.writestr('4ima.pdb', zin.read('4ima.pdb'))
        paths = dict(self.paths, input_clusters_zip=clusters_zip,
                     output_pdb_path=str(Path(self.properties['path']) / 'output_bindingsite_no_ligand.pdb'))
        with pytest.raises(SystemExit):
            bindingsite(properties=self.properties, **paths)
        assert not Path(paths['output_pdb_path']).exists()
