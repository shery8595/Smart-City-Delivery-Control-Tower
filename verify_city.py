import numpy as np
from oel_instance import make_instance
from config.team_config import get_cms_ids
from core import ext,meta,city,identity

if __name__=="__main__":
    instance,grid = make_instance(get_cms_ids())
    assert instance["instance_id"]==meta["instance_id"]
    assert np.array_equal(grid,city.grid)
    from oel_instance import make_project_extension
    assert make_project_extension(get_cms_ids())==ext
    print(identity,"Verified OEL city",meta["instance_id"])
