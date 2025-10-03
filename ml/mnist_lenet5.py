#!/usr/bin/env python3
"""
Train a LeNet-5 style CNN on MNIST using Keras (TensorFlow backend).
Saves best model to ../models/lenet5_mnist.keras and prints test accuracy.
"""
from __future__ import annotations
import os
from pathlib import Path

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")

import numpy as np
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers

# Reproducibility
SEED = int(os.environ.get("PYTHONHASHSEED", "42"))
np.random.seed(SEED)
keras.utils.set_random_seed(SEED)


def load_mnist() -> tuple[tuple[np.ndarray, np.ndarray], tuple[np.ndarray, np.ndarray]]:
    (x_train, y_train), (x_test, y_test) = keras.datasets.mnist.load_data()
    # Original LeNet-5 expects 32x32; MNIST is 28x28. Pad by 2 pixels each side.
    x_train = np.pad(x_train, ((0, 0), (2, 2), (2, 2)), mode="constant")
    x_test = np.pad(x_test, ((0, 0), (2, 2), (2, 2)), mode="constant")
    # Normalize to [0,1] and add channel dimension
    x_train = (x_train.astype("float32") / 255.0)[..., np.newaxis]
    x_test = (x_test.astype("float32") / 255.0)[..., np.newaxis]
    return (x_train, y_train), (x_test, y_test)


def build_lenet5(num_classes: int = 10, input_shape: tuple[int, int, int] = (32, 32, 1)) -> keras.Model:
    inputs = keras.Input(shape=input_shape)

    # C1: 6x (5x5) conv, tanh, valid -> 28x28x6
    x = layers.Conv2D(filters=6, kernel_size=(5, 5), activation="tanh", padding="valid", name="C1")(inputs)
    # S2: 2x2 average pooling with stride 2, followed by tanh -> 14x14x6
    x = layers.AveragePooling2D(pool_size=(2, 2), strides=2, name="S2")(x)
    x = layers.Activation("tanh")(x)

    # C3: 16x (5x5) conv, tanh, valid -> 10x10x16
    x = layers.Conv2D(filters=16, kernel_size=(5, 5), activation="tanh", padding="valid", name="C3")(x)
    # S4: 2x2 average pooling, tanh -> 5x5x16
    x = layers.AveragePooling2D(pool_size=(2, 2), strides=2, name="S4")(x)
    x = layers.Activation("tanh")(x)

    # C5: 120x (5x5) conv, tanh, valid -> 1x1x120
    x = layers.Conv2D(filters=120, kernel_size=(5, 5), activation="tanh", padding="valid", name="C5")(x)

    x = layers.Flatten(name="flatten")(x)

    # F6: fully connected layer with 84 units, tanh
    x = layers.Dense(84, activation="tanh", name="F6")(x)

    # Output: 10 way softmax
    outputs = layers.Dense(num_classes, activation="softmax", name="output")(x)

    model = keras.Model(inputs=inputs, outputs=outputs, name="LeNet5")
    return model


def main() -> None:
    (x_train, y_train), (x_test, y_test) = load_mnist()

    model = build_lenet5()
    model.compile(
        optimizer=keras.optimizers.Adam(learning_rate=1e-3),
        loss=keras.losses.SparseCategoricalCrossentropy(),
        metrics=["accuracy"],
    )

    models_dir = Path(__file__).resolve().parent.parent / "models"
    models_dir.mkdir(parents=True, exist_ok=True)
    model_path = models_dir / "lenet5_mnist.keras"

    callbacks = [
        keras.callbacks.ModelCheckpoint(
            filepath=str(model_path),
            monitor="val_accuracy",
            save_best_only=True,
            save_weights_only=False,
            mode="max",
            verbose=1,
        ),
        keras.callbacks.EarlyStopping(monitor="val_accuracy", patience=5, restore_best_weights=True),
    ]

    batch_size = int(os.environ.get("BATCH_SIZE", "128"))
    epochs = int(os.environ.get("EPOCHS", "15"))

    history = model.fit(
        x_train,
        y_train,
        validation_split=0.1,
        epochs=epochs,
        batch_size=batch_size,
        callbacks=callbacks,
        verbose=2,
    )

    test_loss, test_acc = model.evaluate(x_test, y_test, verbose=0)
    print(f"Test accuracy: {test_acc:.4f}")
    print(f"Saved model to: {model_path}")


if __name__ == "__main__":
    main()
