import os
from glob import glob

from setuptools import setup

package_name = 'minipupper2-walk-show'

setup(
    name=package_name,
    version='0.0.0',
    package_dir={'': 'minipupper2-walk-show'},
    py_modules=[
        'dance_server',
        'pose_controller',
        'show_client',
        'math_operations',
        'episode',
        'episode_walk',
    ],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (
            os.path.join('share', package_name, 'launch'),
            glob(os.path.join('launch', '*launch.[pxy][yma]*')),
        ),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Ivan Berman',
    maintainer_email='fingerling42@proton.me',
    description='Local walk and dance show for Mini Pupper 2',
    license='Apache-2.0',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'mini_pupper_dance_server = dance_server:main',
            'mini_pupper_pose_controller = pose_controller:main',
            'mini_pupper_show_client = show_client:main',
        ],
    },
)
