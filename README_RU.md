# GenPlan : Generation Vector Residential Plans Based on the Textual Description [[RU](README_RU.md)/[EN](README.md)]

[![scitepress](https://img.shields.io/badge/📃-scitepress-228B22)](https://www.scitepress.org/Papers/2026/142383/142383.pdf),
[![arXiv](https://img.shields.io/badge/📃-arXiv-B22222)](https://arxiv.org/abs/2602.10757) 

Контакты: [Егор Баженов](mailto:tujh.bazhenov.kbn00@mail.ru)

## Схема метода

![](examples/scheme3d.png) 

Мы представляем алгоритм для создания 2D/3D векторных планов жилых помещений на основе текстового описания. 
Этот алгоритм поддерживает несколько вариантов выходных данных. 
Для 2D поддерживается формат SVG.
Для 3D поддерживаются IFC, OBJ, glTF и GIF.

## Пример генерации
| Текстовое описание                                                                                                                                                                                                                     | Растровое изображение        | Векторное изображение        | 3D изображение               |
|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|------------------------------|------------------------------|------------------------------|
| A minimalist 2D floor plan of an empty studio apartment without any text, featuring clean black lines and white spaces, showcasing an open layout with designated areas for living, sleeping, and kitchen.  without words on a picture | ![](examples/pngs/test3.png) | ![](examples/svgs/test3.svg) | ![](examples/gifs/test3.gif) |

## Использование

1. ``git clone https://github.com/CTLab-ITMO/GenPlan``
2. ``pip install requirements.txt``
3. ``python pipeline.py --text "your text promt" --generation_model "model_name"  --result_type "2d/3d"  --formats "gif, gltf, ifc, obj" --control_image_coordinates "list of coordinates pairs"``

### Параметры запуска скрипта

| Название параметра          | Описание                                                                                                                                     |
|-----------------------------|----------------------------------------------------------------------------------------------------------------------------------------------|
| --text                      | Текстовое описание плана.                                                                                                                    | 
| --generation_model          | Модель для генерации. Может быть одной из [этих](dto/input_params/gen_model_type.py). По умолчанию используется SDXL.                        | 
| --result_type               | Ожидаемый тип результата. Это может быть 2D или 3D. По умолчанию используется формат 2D.                                                     | 
| --formats                   | Ожидаемые форматы результатов. Для 2D - только SVG. Для 3D - [все форматы](dto/input_params/resultl_type.py). По умолчанию используется SVG. | 
| --control_image_coordinates | Список координат 2d-контура на сгенерированном плане. По умолчанию не используется.                                                          | 

## Настройка параметров

Настройки для вашей задачи можно выполнять с помощью [файла конфигурации](config.py). 

| Имя параметра      | Описание                                                                | Тип     |
|--------------------|-------------------------------------------------------------------------|---------|
| PNG_PATH           | Путь к сегенерированному растровому изображению                         | String  |
| CLEAN_PNG_PATH     | Путь к обработанному растровому изображению                             | String  |
| BLACK_COLOR_BORDER | Максимальное значение цветовой фильтрации                               | Float   |
| MAX_PERCENTILE     | Максимальная разница пикселей в процентах                               | Float   |
| MAX_VALUE          | Максимальное количество непохожих пикселей                              | Integer |
| MIN_THICKNESS      | Минимальная толщина векторной линии                                     | Integer |
| MAX_DEVIATION      | Максимальное отклонение точек от прямой линии                           | Integer |
| LOSS_SCALE         | Значение скалирования для white loss                                    | Float   |
| EDGING_TYPE        | Тип маски                                                               | String  |
| USE_WHITE_LOSS     | Используется ли white loss (реализовано только с генератором типа SDXL) | Boolean |

## Ссылка

    @conference{visapp26,
        author={Egor Bazhenov and Stepan Kasai and Viacheslav Shalamov and Valeria Efimova},
        title={GenPlan: Generation Vector Residential Plans Based on the Textual Description},
        booktitle={Proceedings of the 21st International Conference on Computer Vision Theory and Applications - Volume 3: VISAPP},
        year={2026},
        pages={283-290},
        publisher={SciTePress},
        organization={INSTICC},
        doi={10.5220/0014238300004084},
        isbn={978-989-758-804-4},
        issn={2184-4321},
    }